"""Secret scan: stop credentials before they leave the machine (commit, push, MR text, evidence, logs).

  secrets_scan.py files  <path>...          scan files (text only; binaries are skipped)
  secrets_scan.py staged <repo-dir>         scan the lines a commit would add (git diff --cached)
  secrets_scan.py range  <repo-dir> <a..b>  scan the lines a range adds (what a push would publish)
  secrets_scan.py text                      scan stdin

Prints one `SECRET: <where> <rule> <masked>` line per hit and exits 1, or prints `SECRETS: none` and exits 0.
The match is masked in the output, so the scan itself never re-leaks the value.
A line carrying `secrets-scan: allow` is skipped (a reviewed false positive). Extra patterns: one regex per line
in the file named by TASK_SECRET_PATTERNS. A repo may list generated files, one glob per line (repo-relative,
`#` comments), in `.secrets-scan-allow` at its root: `staged` and `range` skip their lines. Only a human adds an
entry, for a generated file whose reviewed hits are false positives and which must not be hand-edited.
"""
import fnmatch
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import run, usage

RULES = [
    ("private-key", r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY(?: BLOCK)?-----"),
    ("aws-access-key", r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("github-token", r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})\b"),
    ("gitlab-token", r"\bglpat-[A-Za-z0-9_-]{20,}\b"),
    ("slack-token", r"\bxox[abposr]-[A-Za-z0-9-]{10,}\b"),
    ("slack-webhook", r"https://hooks\.slack\.com/services/[A-Za-z0-9/]{20,}"),
    ("google-api-key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ("stripe-key", r"\b(?:sk|rk)_live_[0-9A-Za-z]{20,}\b"),
    ("llm-api-key", r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}\b"),
    ("npm-token", r"\bnpm_[A-Za-z0-9]{36}\b"),
    ("jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ("url-credentials", r"\b[a-z][a-z0-9+.-]*://[^/\s:@'\"]+:[^/\s@'\"]{3,}@[^\s'\"]+"),
    ("assigned-secret", r"(?i)\b[\w.-]*(?:password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|"
                        r"client[_-]?secret)[\w.-]*\s*[:=]\s*['\"]?(?!\$\{|<|\{|re\.compile\(|%\(|xxx|\*\*\*|changeme|example|"
                        r"dummy|placeholder|redacted|none|null|true|false)[^\s'\"<>]{8,}"),
]
ALLOW = "secrets-scan: allow"


def rules():
    out = [(n, re.compile(p)) for n, p in RULES]
    extra = os.environ.get("TASK_SECRET_PATTERNS")
    if extra and os.path.isfile(extra):
        for i, line in enumerate(open(extra, encoding="utf-8")):
            if line.strip() and not line.startswith("#"):
                out.append((f"custom-{i + 1}", re.compile(line.strip())))
    return out


def mask(s):
    return s[:4] + "…" + f"[{len(s)} chars]" if len(s) > 8 else "…"


def scan_lines(lines, where, compiled):
    hits = []
    for n, line in lines:
        if ALLOW in line:
            continue
        for name, rx in compiled:
            m = rx.search(line)
            if m:
                hits.append(f"SECRET: {where}:{n} {name} {mask(m.group(0))}")
    return hits


def is_binary(path):
    try:
        with open(path, "rb") as f:
            return b"\0" in f.read(8192)
    except OSError:
        return True


def scan_files(paths, compiled):
    hits = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
                hits += scan_files([os.path.join(root, f) for f in files], compiled)
            continue
        if not os.path.isfile(p) or is_binary(p):
            continue
        with open(p, encoding="utf-8", errors="replace") as f:
            hits += scan_lines(enumerate(f, 1), p, compiled)
    return hits


def allowed_paths(repo):
    f = os.path.join(repo, ".secrets-scan-allow")
    if not os.path.isfile(f):
        return []
    return [l.strip() for l in open(f, encoding="utf-8") if l.strip() and not l.lstrip().startswith("#")]


def scan_diff(text, compiled, skip=()):
    hits, path, n = [], "?", 0
    for line in text.splitlines():
        if line.startswith("+++ "):
            path = line[6:] if line.startswith("+++ b/") else line[4:]
        elif line.startswith("@@"):
            m = re.search(r"\+(\d+)", line)
            n = int(m.group(1)) - 1 if m else 0
        elif line.startswith("+") and not line.startswith("+++"):
            n += 1
            if not any(fnmatch.fnmatch(path, g) for g in skip):
                hits += scan_lines([(n, line[1:])], path, compiled)
        elif not line.startswith("-"):
            n += 1
    return hits


def check(hits):
    if hits:
        print("\n".join(hits))
        print("Remove the secret (and rotate it if it was ever pushed), or mark a reviewed false positive with "
              f"`{ALLOW}` on that line.")
        return 1
    print("SECRETS: none")
    return 0


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, args, compiled = argv[0], argv[1:], rules()
    if cmd == "files" and args:
        return check(scan_files(args, compiled))
    if cmd == "staged" and len(args) == 1:
        diff = run(["git", "-C", args[0], "diff", "--cached", "--no-color", "-U0"]).stdout
        return check(scan_diff(diff, compiled, allowed_paths(args[0])))
    if cmd == "range" and len(args) == 2:
        diff = run(["git", "-C", args[0], "diff", "--no-color", "-U0", args[1]]).stdout
        return check(scan_diff(diff, compiled, allowed_paths(args[0])))
    if cmd == "text":
        return check(scan_lines(enumerate(sys.stdin.read().splitlines(), 1), "stdin", compiled))
    usage(__doc__)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

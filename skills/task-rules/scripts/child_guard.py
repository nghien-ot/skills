"""PreToolUse guard: a child session reads its own scope and what it was handed, nothing else.

  child_guard.py <profile>            (reads the hook payload on stdin)

Exit 0 allows the call; exit 2 denies it with one line on stderr that the model reads as the reason.

A child may read:
- inside the task folder (TASK_DIR): only its unit's paths (TASK_UNIT_PATHS) and `repo-types.json`;
- its scope (TASK_SCOPE) and the task worktree (TASK_WORKTREE), minus sibling task folders;
- its task's evidence folder (`<worktree parent>/.task-evidence/<task-slug>`), unless its profile denies `.task-evidence/`;
- every path in its allow file, `$TASK_OWN/.sessions/$TASK_CHILD.allow`: the paths named in each prompt it
  was handed (task_session.py) and the clones and worktrees it created (task_git.py);
- method files and skills, its own transcript folder, Claude's temp output, the task worktree's `.tmp/`,
  toolchain roots, and any root in TASK_READ_ALLOW (separated by os.pathsep: `:` on Linux and macOS, `;` on Windows).
Paths are compared as forward-slash real paths, case-insensitively on Windows, so a drive path matches in either slash style.
An offload (`read_only`) reads only its allow file, its `out/` folder, and the shared roots above.
No child writes into `$HOME/.claude/`, whatever its profile: that holds the harness's config and memory.
Then the profile's `deny` fragments apply to everything that was not handed by path.

A subagent of a child (payload `agent_id`) reads the paths named in its own prompt, within what its
parent may read, plus the shared roots. Read, Grep, and Glob are checked exactly; Bash is checked
best-effort, on path arguments of read commands that exist on disk. A Bash redirect into `/tmp` is refused
too, because the file could not be read back.

A measured run had code children reading the tracking folder 27 times and the code they changed 6
times: 87% of their read context was the coordinator's bookkeeping. Every denied read is context the
child never pays for on its later calls.
"""
import json
import os
import re
import shlex
import sys
from fnmatch import fnmatchcase

DRIVE = re.compile(r"^[a-zA-Z]:[\\/]")

POLICED = {"Read", "Grep", "Glob"}
WRITES = {"Edit", "Write", "NotebookEdit"}
READERS = {"cat", "head", "tail", "less", "more", "sed", "awk", "grep", "egrep", "rg", "find", "ls", "tree",
           "git", "cd", "wc", "diff", "jq", "bat", "file", "stat", "cp", "xargs", "python3", "python", "py",
           "type", "dir", "findstr", "get-content", "gc", "select-string", "get-childitem", "gci"}
OPERATORS = {";", "&&", "||", "|", "&", "(", ")"}
WINDOWS = os.name == "nt"


def norm(p):
    p = p.replace("\\", "/")
    return p.lower() if WINDOWS else p


HOME = norm(os.path.expanduser("~"))
LOCAL = norm(os.environ.get("LOCALAPPDATA") or "")
WIN_TOOLCHAIN = tuple(norm(r) for r in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"),
                                         os.environ.get("ProgramData"), os.environ.get("SystemRoot"),
                                         LOCAL and LOCAL + "/programs", LOCAL and LOCAL + "/microsoft/windowsapps",
                                         HOME + "/scoop", HOME + "/appdata/roaming/npm", HOME + "/.local/bin",
                                         LOCAL and LOCAL + "/temp/claude") if r) if WINDOWS else ()
TOOLCHAIN = ("/usr", "/bin", "/sbin", "/opt", "/nix", "/etc", "/private/etc", "/dev", "/System", "/Library",
             "/Applications", "/tmp/claude-", "/private/tmp/claude-", HOME + "/go/pkg/mod", HOME + "/gopath/pkg/mod",
             HOME + "/.cargo",
             HOME + "/.m2", HOME + "/.gradle", HOME + "/.npm", HOME + "/.cache/task-look", HOME + "/.cache/task-monitor",
             HOME + "/.claude/skills", HOME + "/.claude/plugins", HOME + "/.agents/skills") + WIN_TOOLCHAIN
SCOPE_MSG = ("That path is outside your scope and the paths you were handed, so it is not your input. "
             "Your input is your brief, your scope, and the paths named in your prompt. Method and skill "
             "files stay open to all: read one by its full path under ~/.claude/skills/<skill>/. If you need "
             "a fact from elsewhere, ask for it in your result block. Scratch files belong under the task "
             "worktree's .tmp/scratch/, not /tmp.")
OFFLOAD_MSG = ("This session is an offload: its input is the paths its brief names, plus its own out/ folder. "
               "That path is not one of them. Work from the absolute paths the brief gives. If you need a fact "
               "from elsewhere, ask for it in your result block.")


def real(p):
    return norm(os.path.realpath(os.path.expanduser(p))) if p else ""


def under(path, root):
    if root.endswith("*"):  # a handed glob such as `...-P05*`: every sibling sharing the prefix
        root = root.rstrip("*")
        return len(root) > 1 and path.startswith(root)
    return bool(root) and (path == root or path.startswith(root.rstrip("/") + "/") or
                           (root.endswith("-") and path.startswith(root)))


def profile(name):
    here = os.path.dirname(os.path.abspath(__file__))
    try:
        data = json.load(open(os.path.join(here, "profiles.json"), encoding="utf-8"))
    except Exception:
        return None
    return (data.get("profiles") or {}).get(name)


def allow_file_paths():
    own, child = os.environ.get("TASK_OWN"), os.environ.get("TASK_CHILD")
    if not (own and child):
        return []
    try:
        return [real(line.strip()) for line in open(os.path.join(own, ".sessions", child + ".allow"), encoding="utf-8")
                if line.strip()]
    except OSError:
        return []


def shared_roots(payload, prof=None):
    here = os.path.dirname(os.path.abspath(__file__))
    roots = [real(os.path.join(here, "..", "..")), *(real(r) for r in TOOLCHAIN if not r.endswith("-")),
             *(r for r in TOOLCHAIN if r.endswith("-"))]
    if prof and prof.get("add_skills_dir"):
        roots.append(real(os.path.join(here, "..", "..", "..")))
    tp = payload.get("transcript_path") or ""
    if tp:
        roots.append(real(tp[:-len(".jsonl")] if tp.endswith(".jsonl") else tp))
    if os.environ.get("TASK_WORKTREE"):
        roots.append(real(os.path.join(os.environ["TASK_WORKTREE"], ".tmp")))
    roots += [real(r) for r in (os.environ.get("TASK_READ_ALLOW") or "").split(os.pathsep) if r]
    return roots


class Policy:
    def __init__(self, prof, payload):
        self.prof = prof
        self.handed = allow_file_paths()
        self.shared = shared_roots(payload, prof)
        self.taskdir = real(os.environ.get("TASK_DIR"))
        self.scope = real(os.environ.get("TASK_SCOPE"))
        self.worktree = real(os.environ.get("TASK_WORKTREE"))
        self.units = (os.environ.get("TASK_UNIT_PATHS") or "").split()
        self.out = real(os.path.join(os.environ.get("TASK_OWN") or "/nonexistent", "out"))
        self.subagent_paths = subagent_prompt_paths(payload)
        self.evidence = self.evidence_root()

    def evidence_root(self):
        if ".task-evidence/" in (self.prof.get("deny") or []) or not (self.taskdir and self.worktree):
            return None
        # the task slug is the task worktree's branch: its folder is `<tracking-repo>-<task-slug>`
        repo = os.path.basename(real(os.environ.get("TASK_TRACKING_REPO") or "").rstrip("/"))
        name = os.path.basename(self.worktree.rstrip("/"))
        slug = name[len(repo) + 1:] if repo and name.startswith(repo + "-") else \
            self.taskdir.rstrip("/").rpartition("/")[2].split("_", 2)[-1]
        return real(os.path.join(os.path.dirname(self.worktree), ".task-evidence", slug))

    def is_handed(self, path):
        return any(under(path, h) for h in self.handed)

    def owns(self, path):
        for pat in self.units:
            head, _, tail = norm(pat).rpartition("/")
            head = real(head)
            if fnmatchcase(path, head + "/" + tail) or (tail == "*" and path == head):
                return True
        return path == self.taskdir + "/repo-types.json"

    def sibling_task(self, path):
        parent = os.path.dirname(self.taskdir)
        return under(parent, self.worktree) and path != parent and under(path, parent) and not under(path, self.taskdir)

    def parent_allows(self, path):
        if self.is_handed(path) or any(under(path, r) for r in self.shared):
            return True
        if self.evidence and under(path, self.evidence):
            return True
        if self.prof.get("read_only"):
            return under(path, self.out)
        if under(path, self.taskdir):
            return self.owns(path)
        if under(path, self.scope):
            return True
        return under(path, self.worktree) and not self.sibling_task(path)

    def scope_msg(self):
        if self.prof.get("read_only"):
            return OFFLOAD_MSG
        return SCOPE_MSG + (f" Your scope is: {' '.join(self.units)}." if self.units else "")

    def folder_hint(self, path):
        owned = [real(os.path.dirname(p)) for p in self.units]
        if not any(r and r != path and under(r, path) for r in [self.taskdir, self.scope] + owned) and path not in owned:
            return ""
        return (" That folder also holds files that are not yours, so it is refused as a whole: name each file "
                "by its full path instead of a `cd` or `mkdir` there, write a file with the Write tool, and "
                "loop over worktrees with `git -C <full path>`.")

    def clone_hint(self, path):
        if not self.worktree:
            return ""
        parent = os.path.dirname(self.worktree)
        if path == parent or parent.startswith(path.rstrip("/") + "/"):
            return (f" The shared read clones sit beside the task worktree, in {parent}, one per repo. "
                    "Name the repo you need: `task_git.py clone <repo-name>` creates or fetches it and "
                    "grants it to you.")
        if os.path.dirname(path) != parent:
            return ""
        name = os.path.basename(path)
        repo = os.path.basename(real(os.environ.get("TASK_TRACKING_REPO") or "").rstrip("/"))
        if repo and name.startswith(repo + "-"):
            return ""
        return (f" If you need a repo that sits beside the task worktree, `task_git.py clone {name}` "
                "creates or fetches it and grants it to you.")

    def check(self, raw):
        path = real(raw)
        if not path or not self.taskdir:
            return None
        reason = self.refusal(path)
        if reason and not os.path.lexists(path):
            return (f"Refused path: {path}. It does not exist. Take the path as written in your brief "
                    "or the file that cites it: a unit's files sit in the unit's own folder.")
        return reason

    def refusal(self, path):
        if not self.parent_allows(path):
            return f"Refused path: {path}. {self.scope_msg()}{self.clone_hint(path)}{self.folder_hint(path)}"
        if self.subagent_paths is not None and not (
                any(under(path, p) for p in self.subagent_paths) or any(under(path, r) for r in self.shared)):
            return (f"Refused path: {path}. A subagent reads only the paths its brief names. Name this path "
                    "in the brief, or ask your parent for the fact in your reply.")
        if self.is_handed(path):
            return None
        for frag in self.prof.get("deny") or []:
            if denied(path, frag):
                return (f"Refused path: {path}. {frag.strip('/')} carries the parent's record of earlier "
                        f"work. Your input is your brief and the paths you were handed; ask for a missing "
                        f"fact in your result block.")
        return None


def prompt_paths(text, base):
    out = []
    for m in re.findall(r"(?<![\w.~/$-])((?:~|\.\.?)?/[^\s`\"'<>()|,;]+|[A-Za-z]:[\\/][^\s`\"'<>()|,;]+)", text or ""):
        p = m.split("#")[0].rstrip(".:")
        if not p.startswith(("/", "~")) and not DRIVE.match(p):
            p = os.path.join(base, p)
        p = real(p)
        if p not in ("/", "") and p != HOME and not DRIVE.fullmatch(p.rstrip("/") + "/"):
            out.append(p)
    return out


def subagent_prompt_paths(payload):
    agent, tp = payload.get("agent_id"), payload.get("transcript_path") or ""
    if not agent or not tp.endswith(".jsonl"):
        return None
    try:
        with open(os.path.join(tp[:-len(".jsonl")], "subagents", f"agent-{agent}.jsonl"), encoding="utf-8", errors="replace") as f:
            first = json.loads(f.readline())
    except (OSError, ValueError):
        return None
    content = (first.get("message") or {}).get("content")
    if isinstance(content, list):
        content = " ".join(c.get("text", "") for c in content if isinstance(c, dict))
    return prompt_paths(content if isinstance(content, str) else "", payload.get("cwd") or os.getcwd())


HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)


def bash_paths(command):
    command = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + "\n", command)  # a heredoc body is text, not path arguments
    if WINDOWS:
        command = command.replace("\\", "/")
    command = command.replace("\n", " ; ")  # a newline ends a command like `;`, so a `cd` on one line marks the next lines as moved
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return
    segment = []
    moved = False  # after a `cd`, a `../` token names a place the hook's own cwd cannot resolve
    for tok in tokens + [";"]:
        if tok in OPERATORS or set(tok) <= set(";&|()"):
            yield from segment_paths(segment, moved)
            moved = moved or bool(segment) and norm(os.path.basename(segment[0])) == "cd"
            segment = []
        else:
            segment.append(tok)


def tmp_redirect(command):
    command = HEREDOC.sub(lambda m: m.group(0).split("\n", 1)[0] + "\n", command)
    try:
        lex = shlex.shlex(command.replace("\n", " ; "), posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return ""
    for op, tok in zip(tokens, tokens[1:]):
        if set(op) <= set(">&") and ">" in op and re.match(r"(?:/private)?/tmp/(?!claude-)", tok):
            return tok
    return ""


def segment_paths(seg, moved=False):
    while seg and "=" in seg[0] and not seg[0].startswith(("/", "-")):
        seg = seg[1:]
    if not seg or norm(os.path.basename(seg[0])).removesuffix(".exe") not in READERS:
        return
    for tok in seg[1:]:
        tok = tok.split("=", 1)[1] if tok.startswith("-") and "=" in tok else tok
        if moved and tok.startswith("../"):
            continue
        if (tok.startswith(("/", "~", "../")) or DRIVE.match(tok)) and not any(c.isspace() for c in tok):
            if os.path.exists(os.path.expanduser(tok)) and real(tok) != "/" and not DRIVE.fullmatch(real(tok)):
                yield tok


def targets(tool, ti):
    if tool == "Read":
        yield ti.get("file_path") or ""
    elif tool in ("Grep", "Glob"):
        yield ti.get("path") or ""
    elif tool == "Bash":
        yield from bash_paths(ti.get("command") or "")


def harness_path(ti):
    p = real(ti.get("file_path") or ti.get("notebook_path") or "")
    return p if p.startswith(HOME + "/.claude/") else ""


def write_guard(ti):
    out = real(os.path.join(os.environ.get("TASK_OWN") or "/nonexistent", "out"))
    if under(real(ti.get("file_path") or ti.get("notebook_path") or ""), out):
        return 0
    print(f"This session is an offload: it reads and answers, and changes nothing. Write your answer to {out}/ "
          "and name that file in the REPORT line of your session result.", file=sys.stderr)
    return 2


def denied(path, frag):
    """A fragment naming a file matches the basename; one naming a directory matches any path component."""
    frag = frag.strip("/")
    parts = path.split("/")
    if "." in frag and not frag.startswith("."):
        return parts[-1] == frag
    return frag in parts


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    prof = profile(argv[0])
    if prof is None:
        return 0
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return 0
    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") or {}
    if tool in WRITES and prof.get("read_only"):
        return write_guard(ti)
    harness = harness_path(ti) if tool in WRITES else ""
    if harness:
        print(f"Refused path: {harness}. {HOME}/.claude holds the harness's own config and memory, which no child "
              "changes. Your memory is the task record: put the lesson in your unit's result, or in the phase's "
              "reviews file.", file=sys.stderr)
        return 2
    if tool not in POLICED and tool != "Bash":
        return 0
    policy = Policy(prof, payload)
    redirect = tmp_redirect(ti.get("command") or "") if tool == "Bash" and policy.taskdir else ""
    if redirect:
        print(f"Refused path: {redirect}. A file written to /tmp cannot be read back: every later read of /tmp "
              "is refused. Write it under the task worktree's .tmp/scratch/ instead.", file=sys.stderr)
        return 2
    for target in targets(tool, ti):
        reason = policy.check(target)
        if reason:
            print(reason, file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

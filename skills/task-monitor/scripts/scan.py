"""What changed in a running task since the last scan, as a few signal lines. No model, no writes to the task.

  scan.py <task-dir>

A folder holding another task's record folded in whole (`imported/`) is history, not activity, so it is not scanned.

State lives in ~/.cache/task-monitor/<task-slug>/state.json (TASK_MONITOR_HOME overrides the root), so each
signal is printed once, the first scan after it appears. Output, one `KEY: value` per line:

  PHASE: <name> <status>          every row of TASK.md's phase table
  RUNNING: true|false             a phase is `running` or a non-monitor child turn is; false means the monitor can stop
  SIGNAL: <kind> <file>:<line> <detail>
  BASELINE: <kind> <n>            first scan of a task already under way: counts per kind, recorded, not listed
  MORE: <n>                       signals past TASK_MONITOR_MAX_SIGNALS (default 12), printed on the next scan
  QUIET: true                     no new signal

Signal kinds:
  STATE     a SESSIONS.md row is blocked, failed, or abandoned
  ROUND     a unit reaches its last allowed round
  CAP       a unit runs a round past its cap: 3, or the last round of the range TASK.md grants its
            phase (a range line naming one phase scopes to it; an unphased line is global)
  GUARD     a child read was denied by child-guard.py or image-guard.py
  RESULT    a session's own result block at the end of its log reports blocked or failed, or has no SKILLS
            line; a child's result echoed inside a tool output is not its own
  ERRORS    a turn has TASK_MONITOR_ERRORS (default 5) or more failed commands
  HEAVY     a turn passed TASK_MONITOR_HEAVY_CALLS (default 120) tool calls
  REPEAT    the same command shape ran in TASK_MONITOR_REPEAT (default 4) or more units: a script candidate
  USER      a new `· user` block in logs/main.md (any new line in a log the mirror did not write):
            what the user had to say or correct. A line in TASK.md's ## Feedback that is not the
            pipeline's own record is signalled too; the record itself (task-rules writes it) is not
"""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

LOG_HEAD = re.compile(r"^# (\S+) · turn (\d+)")
FEEDBACK_ROW = re.compile(r"^- \d{4}-\d\d-\d\d .*→ feedback/\S+\.md$")
HOOK_PREFIX = re.compile(r"^.*?hook error: \[[^\]]*\]\s*:?\s*")
TOOL = re.compile(r"^\*\*→ (\w+)\*\* `(.*)`\s*$")
GUARD = re.compile(r"That path is outside your scope|carries the parent's record of earlier work|"
                   r"A subagent reads only the paths its brief names|vision subagent")
FAILED = re.compile(r"(Exit code [1-9]\d*|command not found|No such file or directory|Traceback \(most recent)")
ROUND = re.compile(r"^(.*?)(?:-[a-z-]+)?-R(\d+)$")
TRUNC = re.compile(r" … \[\d+ more chars\]$")
SUBST = re.compile(r"\$\([^()]*\)|`[^`]*`")
RESULT_TAIL = 20
TRIVIAL = {"cd", "echo", "printf", "ls", "cat", "head", "tail", "sed", "awk", "grep", "rg", "find", "wc", "git",
           "mkdir", "test", "[", "true", "sort", "uniq", "cut", "tr", "jq", "date", "sleep", "pwd", "export",
           "source", ".", "set", "for", "while", "until", "if", "do", "done", "then", "elif", "else", "fi",
           "case", "esac", "select", "break", "continue", "return", "local", "exit", "shift", "trap", "wait",
           "eval", "exec", "unset", "declare", "stat", "diff", "file", "xargs",
           "rm", "cp", "mv", "nl", "touch", "chmod", "ln", "basename", "dirname", "realpath", "readlink", "tee",
           "node", "npm", "npx", "yarn", "pnpm", "bun", "bunx", "jest", "tsc", "eslint",
           "prettier", "go", "make", "cargo", "gradle", "mvn", "pytest"}
PIPELINE = {p.name for p in Path(__file__).resolve().parents[2].glob("*/scripts/*.py")}
WRAPPERS = {"bash", "sh", "zsh", "env", "time", "command", "nohup", "timeout", "sudo", "py", "python", "python3",
            "py.exe", "python.exe", "python3.exe", "-3", "-I", "-u", "-m"}
PHASE_ROW = re.compile(r"^\|\s*(discover|plan|implement)\s*\|\s*([\w-]+)\s*\|")


def env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def load_state(path):
    try:
        return json.load(open(path, encoding="utf-8"))
    except (OSError, ValueError):
        return {"offsets": {}, "seen": [], "shapes": {}, "pending": []}


def child_running(task):
    sessions = os.path.join(task, ".sessions")
    for name in os.listdir(sessions) if os.path.isdir(sessions) else []:
        if name.endswith(".state") and not name.startswith("monitor-"):
            with open(os.path.join(sessions, name), encoding="utf-8", errors="replace") as f:
                if f.read().strip() == "running":
                    return True
    return False


def split_top(cmd):
    parts, buf, quote, i = [], [], None, 0
    while i < len(cmd):
        ch = cmd[i]
        if quote:
            if ch == quote:
                quote = None
            buf.append(ch)
            i += 1
        elif ch in "'\"":
            quote = ch
            buf.append(ch)
            i += 1
        elif ch in "|;" or (ch == "&" and cmd[i + 1:i + 2] == "&"):
            parts.append("".join(buf))
            buf = []
            i += 2 if cmd[i + 1:i + 2] == ch else 1
        else:
            buf.append(ch)
            i += 1
    parts.append("".join(buf))
    return parts


def command_shape(raw):
    cut = bool(TRUNC.search(raw))
    raw = TRUNC.sub("", raw)
    try:
        cmd = json.loads(raw).get("command", "")
    except ValueError:
        m = re.search(r'"command":\s*"((?:[^"\\]|\\.)*)', raw)
        cmd = m.group(1).replace("\\n", "\n").replace('\\"', '"') if m else ""
    if cut:
        cmd = cmd.rsplit(None, 1)[0]
    for part in split_top(SUBST.sub("", cmd.split("\n")[0])):
        words = [w for w in part.split() if w != "\\" and "=" not in w.split("/")[0] and not re.match(r"^\d*[<>&]", w)]
        words = [w.replace("\\", "/") for w in words]
        while words and os.path.basename(words[0]) in WRAPPERS:
            words = words[1:]
        if not words or os.path.basename(words[0]) in TRIVIAL:
            continue
        if not re.match(r"^[A-Za-z][\w.+-]{2,}$", os.path.basename(words[0])):
            return ""
        if "/skills/" in words[0] or os.path.basename(words[0]).strip("'\"") in PIPELINE:
            return ""
        sub = next((w for w in words[1:] if re.match(r"^[A-Za-z][\w.:-]*$", w)), "")
        return f"{os.path.basename(words[0])} {sub}".strip()
    return ""


def details_mask(lines):
    depth, out = 0, []
    for ln in lines:
        opened, closed = "<details>" in ln, "</details>" in ln
        if opened and not closed:
            depth += 1
        out.append(depth > 0)
        if closed and not opened:
            depth = max(0, depth - 1)
    return out


def scan_log(path, start, rel, state, emit):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    child = turn = None
    if lines:
        m = LOG_HEAD.match(lines[0])
        if m:
            child, turn = m.group(1), m.group(2)
    key = f"{child or rel}.{turn or 0}"
    r = ROUND.match(child or "")
    unit = r.group(1) if r else (child or rel)
    calls = sum(1 for ln in lines if TOOL.match(ln))
    if calls >= env_int("TASK_MONITOR_HEAVY_CALLS", 120):
        emit("HEAVY", rel, 1, f"{key} {calls} tool calls", key)
    fails = [i for i, ln in enumerate(lines, 1) if FAILED.search(ln)]
    if len(fails) >= env_int("TASK_MONITOR_ERRORS", 5):
        emit("ERRORS", rel, fails[0], f"{key} {len(fails)} failed commands", key)
    fenced = details_mask(lines)
    result_at = None
    tail = len(lines) - RESULT_TAIL
    for i, ln in enumerate(lines[start:], start + 1):
        t = TOOL.match(ln)
        if t and t.group(1) == "Bash":
            shape = command_shape(t.group(2))
            if shape:
                units = state["shapes"].setdefault(shape, [])
                if unit not in units:
                    units.append(unit)
                if len(units) >= env_int("TASK_MONITOR_REPEAT", 4):
                    emit("REPEAT", rel, i, f"'{shape}' run by {len(units)} units", shape)
        if HOOK_PREFIX.search(ln) and GUARD.search(ln) and not t:
            emit("GUARD", rel, i, HOOK_PREFIX.sub("", ln.strip())[:160], f"{rel}:{i}")
        if i > tail and not fenced[i - 1] and re.match(r"^STATUS: *(done|blocked|failed)", ln):
            result_at = i
            if not ln.strip().endswith("done"):
                emit("RESULT", rel, i, f"{key} {ln.strip()}", f"{key}:status")
    if result_at and not any(ln.startswith("SKILLS:") for ln in lines[result_at:result_at + 8]):
        emit("RESULT", rel, result_at, f"{key} no SKILLS line", f"{key}:skills")
    return len(lines)


PHASE_WORD = {"plan": re.compile(r"\bplans?\b", re.I),
              "implement": re.compile(r"\bimplement(?:s|ed|ation|ing)?\b", re.I),
              "discover": re.compile(r"\bdiscover(?:y|ies|ed|ing)?\b", re.I)}
PHASE_DIR = {"plans": "plan", "implementation": "implement", "discover": "discover"}


def cap_phase(rel):
    return PHASE_DIR.get(rel.split(os.sep)[0]) if os.sep in rel else None


def round_cap(task, phase=None):
    cap = 3
    for ln in read_text(os.path.join(task, "TASK.md")).splitlines():
        low = ln.lower()
        if "extra round unasked" in low:
            cap = max(cap, 4)
        if "cap" not in low:
            continue
        named = {p for p, rx in PHASE_WORD.items() if rx.search(low)}
        if phase and len(named) == 1 and phase not in named:
            continue
        for _, hi in re.findall(r"R(\d+)\s*[\u2013\u2014-]\s*R(\d+)", ln):
            cap = max(cap, int(hi))
    return cap

def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def main(argv):
    if len(argv) != 1:
        print(__doc__)
        return 2
    task = os.path.realpath(argv[0])
    if not os.path.isdir(task):
        print(f"ERROR: no such task dir: {argv[0]}", file=sys.stderr)
        return 2
    slug = os.path.basename(task)
    home = os.environ.get("TASK_MONITOR_HOME") or os.path.expanduser("~/.cache/task-monitor")
    os.makedirs(os.path.join(home, slug), exist_ok=True)
    state_path = os.path.join(home, slug, "state.json")
    state = load_state(state_path)
    seen = set(state["seen"])
    fresh = []

    def emit(kind, rel, line, detail, ident):
        tag = hashlib.sha1(f"{kind}|{ident}".encode()).hexdigest()[:12]
        if tag not in seen:
            seen.add(tag)
            fresh.append(f"SIGNAL: {kind} {rel}:{line} {detail}")

    task_md = os.path.join(task, "TASK.md")
    running = False
    if os.path.exists(task_md):
        text = open(task_md, encoding="utf-8", errors="replace").read().splitlines()
        for ln in text:
            m = PHASE_ROW.match(ln)
            if m:
                print(f"PHASE: {m.group(1)} {m.group(2)}")
                running = running or m.group(2) == "running"
        fb = next((i for i, ln in enumerate(text) if ln.strip() == "## Feedback"), None)
        if fb is not None:
            end = next((i for i in range(fb + 1, len(text)) if text[i].startswith("## ")), len(text))
            body = end - fb - 1  # offsets count lines after the heading, so edits above it do not shift them
            prev = state["offsets"].get("TASK.md#fbbody", body)
            if body > prev:
                new = [text[i].strip() for i in range(fb + 1 + prev, end) if text[i].strip()]
                if any(not FEEDBACK_ROW.match(ln) for ln in new):
                    emit("USER", "TASK.md", fb + 2 + prev, f"## Feedback lines {fb + 2 + prev}-{end}", f"fb{end}")
            state["offsets"]["TASK.md#fbbody"] = body
    running = running or child_running(task)
    print(f"RUNNING: {str(running).lower()}")

    for root, dirs, files in os.walk(task):
        dirs[:] = [d for d in dirs if d not in (".git", ".sessions", "node_modules", "imported")]
        for name in sorted(files):
            path = os.path.join(root, name)
            rel = os.path.relpath(path, task)
            if name == "SESSIONS.md":
                cap = round_cap(task, cap_phase(rel))
                for i, ln in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
                    cells = [c.strip() for c in ln.split("|")]
                    if len(cells) < 7 or cells[1] in ("Child", "") or set(cells[1]) <= set("-"):
                        continue
                    child, turns, status = cells[1], cells[4], cells[5]
                    if status in ("blocked", "failed", "abandoned"):
                        emit("STATE", rel, i, f"{child} turn {turns} {status}", f"{child}.{turns}.{status}")
                    r = ROUND.match(child)
                    if r and int(r.group(2)) == cap:
                        emit("ROUND", rel, i, f"{r.group(1)} reached its last round {cap}", f"{r.group(1)}:{cap}")
                    elif r and int(r.group(2)) > cap:
                        emit("CAP", rel, i, f"{r.group(1)} ran past the round cap ({child})", f"{r.group(1)}:cap")
            elif name.endswith(".md") and os.sep + "logs" + os.sep in os.sep + rel and not name.startswith("monitor-"):
                size = os.path.getsize(path)
                off = state["offsets"].get(rel, [0, 0])
                if size == off[0]:
                    continue
                if rel == os.path.join("logs", "main.md"):
                    lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
                    n = len(lines)
                    mirrored = any(re.match(r"### \S+ · ", l) for l in lines)
                    said = [i for i in range(off[1], n) if re.match(r"### \S+ · user", lines[i])]
                    if said or (n > off[1] and not mirrored):
                        first = said[0] + 1 if said else off[1] + 1
                        emit("USER", rel, first, f"lines {first}-{n}", f"main{n}")
                else:
                    n = scan_log(path, off[1] if size > off[0] else 0, rel, state, emit)
                state["offsets"][rel] = [size, n]

    if not state.get("baselined"):
        state["baselined"] = True
        if len(fresh) > env_int("TASK_MONITOR_MAX_SIGNALS", 12):
            kinds = {}
            for ln in fresh:
                kinds[ln.split()[1]] = kinds.get(ln.split()[1], 0) + 1
            for kind, n in sorted(kinds.items()):
                print(f"BASELINE: {kind} {n}")
            fresh = []
    cap = env_int("TASK_MONITOR_MAX_SIGNALS", 12)
    queue = state.get("pending", []) + fresh
    for ln in queue[:cap]:
        print(ln)
    state["pending"] = queue[cap:]
    if state["pending"]:
        print(f"MORE: {len(state['pending'])}")
    if not queue:
        print("QUIET: true")
    state["seen"] = sorted(seen)
    tmp = f"{state_path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, state_path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

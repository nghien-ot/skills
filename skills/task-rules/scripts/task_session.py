"""Spawn, resume, and track claude sub-sessions for the task pipeline, on Linux, macOS, and Windows.

  task_session.py run      <own> <child> <scope> <prompt> [auto|keep|fresh]
                                                            run the child's next turn (blocks; launch it in the
                                                            background). auto (default) resumes, and resets a child past
                                                            TASK_RESET_TOKENS unless it is a scope role (plan-P<NN>-*,
                                                            implement-P<NN>-*); keep always resumes; fresh starts a new
                                                            session under the same name
  task_session.py handoff  <own> <child> <scope> <purpose>  run a handoff turn; the doc lands in <own>/handoffs/
  task_session.py wait     <own>                            block until no child of <own> is running
  task_session.py wait-any <own> [seconds]                  block until a child turn of <own> ends (prints ENDED lines,
                                                            exit 0), none runs (NONE-RUNNING, exit 0), or the seconds
                                                            pass (TIMEOUT, exit 3; default 540, under the 10-minute
                                                            tool limit). The coordinator's loop, in either backend
  task_session.py await    <own>                            asyncRewake Stop hook (interactive backend only), a backstop:
                                                            once an ended turn stays unnoticed TASK_AWAIT_GRACE seconds
                                                            (default 30), print it and exit 2, which wakes the parent
  task_session.py table    <own>                            regenerate <own>/SESSIONS.md
  task_session.py session  <task-worktree>                  print the task's session name and how to watch its children
  task_session.py list     [<task-worktree>|<name>]         list live children: session, child, backend, state
  task_session.py attach   [<task-worktree>|<name>] [<child>]  watch a child live and type into it (Ctrl-] detaches);
                                                            with no child, pick one from a numbered list
  task_session.py repair   <own>                            fix stale turns: a `running` turn whose runner died becomes
                                                            `abandoned` (or `done`/`blocked` from a later Stop that
                                                            carries a result block); marks every ended turn noticed
  task_session.py route    <child>                          print the profile, unit, backend, and model the name resolves to

Backends (setup.py records the choice in ~/.task-pipeline/config.json; TASK_SESSION_BACKEND overrides):
  interactive  each child is a real interactive claude session in a pseudo-terminal hosted by ptyhost.py, detached
               from every window, one per child; `attach` shows it live, like a tmux window. A `blocked` child keeps
               running for a human to answer there. Windows needs pywinpty.
  headless     each turn is `claude -p` with stream-json output. Nothing to attach to: `attach` follows the turn's log.
               For plans that do not allow non-interactive use, choose interactive.

<own> is the absolute path of the folder the parent owns. Per child it keeps .sessions/<child>.{id,turn,scope}
and per turn .sessions/<child>.<n>.{state,prompt,result,exit}. The readable transcript, <own>/logs/<child>.<n>.md,
is refreshed while the turn runs and kept when it crashes. A failed turn is retried once (rate limits: waits and
retries up to 5 times). A turn with no transcript activity for TASK_STALL_MINUTES ends `blocked`.

<scope> is the directory the child runs in, declared by the parent. The script refuses a scope that is missing,
is not a directory, is not inside a git worktree, or lies outside the workspace.

Env: TASK_PERMISSION_MODE (default bypassPermissions), TASK_MAX_PARALLEL (default 4), TASK_MAX_WINDOWS (default 8),
     TASK_STALL_MINUTES (default 20) or TASK_STALL_SECONDS, TASK_LOOP_STALL_MINUTES (default 75) or
     TASK_LOOP_STALL_SECONDS, TASK_CLAUDE_MODEL, TASK_SHELL (a wrapper: `TASK_SHELL -c <command>`),
     TASK_AWAIT_HOURS (default 12), TASK_AWAIT_GRACE (default 30), TASK_RESET_TOKENS (default 120000),
     TASK_INJECT (paste|file: how a multi-line prompt reaches an interactive child; default paste, file on Windows).

A prompt that starts with `/loop ` runs under Claude Code's /loop in the interactive backend: each iteration ends
with a stop that carries no session-result block, and the turn completes only when an iteration ends with one.
"""
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ptyhost
from tasklib import (WINDOWS, config_path, die, kill_pid, main_checkout, workspace_root, pid_alive, posix, read, real, setting, spawn_detached,
                     toplevel, usage, write)

HERE = Path(__file__).resolve().parent
SKILLS_DIR = HERE.parent.parent
PROFILES = json.loads((HERE / "profiles.json").read_text(encoding="utf-8"))
HOSTS = config_path().parent / "hosts"
STALE_ENV = ("CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_SESSION_ATTENDED",
             "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_EXECPATH", "CLAUDE_CODE_VERSION")
RESULT_KEYS = re.compile(r"^(STATUS|REPORT|NEEDS-HUMAN|SKILLS|SUMMARY|VERDICT|MR|HANDOFF):", re.M)
TRUST = re.compile(r"trust\s*this\s*folder|one\s*you\s*trust", re.I)
RATE = re.compile(r"rate.?limit|\b429\b|overloaded|usage limit", re.I)
RESULT_BLOCK = ("end with the session-result block, unfenced: STATUS: done|blocked|failed, then REPORT:, "
                "NEEDS-HUMAN:, SKILLS:, SUMMARY:.")


def env_int(name, default):
    try:
        return int(os.environ.get(name) or default)
    except ValueError:
        return default


def backend():
    b = setting("session_backend", "TASK_SESSION_BACKEND")
    if b not in ("interactive", "headless"):
        die("no session backend chosen; run setup.py (task-rules/scripts/setup.py) once, "
            "or set TASK_SESSION_BACKEND=interactive|headless")
    return b


def stall_seconds(loop=False):
    if loop:
        return env_int("TASK_LOOP_STALL_SECONDS", env_int("TASK_LOOP_STALL_MINUTES", 75) * 60)
    return env_int("TASK_STALL_SECONDS", env_int("TASK_STALL_MINUTES", 20) * 60)


def hq(s):
    return '"' + str(s).replace("\\", "/").replace('"', '\\"') + '"'


def py_hook(script, *args):
    return " ".join([hq(sys.executable), hq(HERE / script)] + [hq(a) for a in args])


def load_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def final_status(text):
    m = re.search(r"^STATUS: *(done|blocked|failed) *$", text or "", re.M)
    return m.group(1) if m else ""


def bg_running(stop):
    return sum(1 for t in (stop.get("background_tasks") or []) if t.get("status") == "running")


def line_count(path):
    try:
        with open(path, "rb") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def wakeups_since(transcript, start):
    n = 0
    try:
        with open(transcript, encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f):
                if i < start:
                    continue
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                if ev.get("type") != "assistant":
                    continue
                for c in (ev.get("message") or {}).get("content") or []:
                    if isinstance(c, dict) and c.get("type") == "tool_use" and c.get("name") in ("ScheduleWakeup", "CronCreate"):
                        n += 1
    except OSError:
        pass
    return n


def sdir(own):
    return Path(own) / ".sessions"


def turn_bases(own):
    return sorted(p.with_suffix("") for p in sdir(own).glob("*.state"))


def base_parts(base):
    child, _, turn = base.name.rpartition(".")
    return child, turn


def stale(base):
    pid = read(str(base) + ".pid").strip()
    return not pid or not pid_alive(pid)


def running_count(own):
    n = 0
    for b in turn_bases(own):
        f = Path(str(b) + ".state")
        if read(f).strip() != "running":
            continue
        if stale(b):
            write(f, "abandoned\n")
        else:
            n += 1
    return n


def session_name(own):
    top = toplevel(own) or real(own)
    name = re.sub(r"[.:\s]", "-", Path(top).name)
    return f"{name}-{hashlib.sha1(top.lower().encode() if WINDOWS else top.encode()).hexdigest()[:6]}"


def host_dir(own):
    d = HOSTS / session_name(own)
    d.mkdir(parents=True, exist_ok=True)
    return d


def host_state(own, child):
    return host_dir(own) / f"{child}.json"


def headless_state(own, child):
    return host_dir(own) / f"{child}.headless.json"


def window_alive(own, child):
    return ptyhost.alive(host_state(own, child))


def end_window(own, child):
    st = host_state(own, child)
    if st.exists():
        ptyhost.kill(st)
        st.unlink(missing_ok=True)


def live_children(d):
    out = []
    for f in sorted(Path(d).glob("*.json")):
        if f.name.endswith(".headless.json"):
            info = load_json(f)
            if pid_alive(info.get("pid")):
                out.append((f.name[:-len(".headless.json")], "headless", f, info))
        elif ptyhost.alive(f):
            out.append((f.stem, "interactive", f, load_json(f)))
    return out


def window_count(own):
    return len(live_children(host_dir(own)))


def validate_scope(own, scope):
    if not scope:
        die("no scope given")
    if not os.path.isdir(scope):
        die(f"scope is not a directory: {scope}")
    top = toplevel(scope)
    if not top:
        die(f"scope is not inside a git worktree: {scope}")
    mc = main_checkout(own)
    root = workspace_root(own)
    t, r = os.path.normcase(real(top)), os.path.normcase(real(root))
    inside = os.path.commonpath([t, r]) == r and not same(top, root)
    if not (inside or same(top, mc) or os.path.commonpath([t, os.path.normcase(real(os.path.dirname(mc)))]) == os.path.normcase(real(os.path.dirname(mc)))):
        die(f"scope is outside the workspace {root}: {scope}")


def same(a, b):
    return os.path.normcase(real(a)) == os.path.normcase(real(b))


def has_step(c, step):
    return c.endswith(f"-{step}") or f"-{step}-" in c


def scope_role(c):
    return bool(re.match(r"^(?:plan|implement)-P[^-]*-", c))


def child_profile(c):
    if c.startswith("offload-"):
        return "offload"
    if c.startswith("monitor-"):
        return "monitor"
    if c.startswith("phase-"):
        return "coordinator"
    if c.startswith(("one-pager-", "ask-")):
        return "orchestrator"
    if "-receive-review-" in c or has_step(c, "work"):
        return "work"
    if has_step(c, "review"):
        return "review"
    if has_step(c, "test"):
        return "test"
    if c.startswith("mr-watch-"):
        return "babysit"
    if has_step(c, "raise") or has_step(c, "mr"):
        return "raise-mr"
    if has_step(c, "babysit"):
        return "babysit"
    return "work"


def child_model():
    return os.environ.get("TASK_CLAUDE_MODEL") or PROFILES.get("model") or "sonnet"


def child_unit(c):
    if c.startswith("phase-"):
        return re.sub(r"-[0-9]*$", "", c[len("phase-"):])
    if c.startswith("monitor-"):
        return "monitor"
    if c.startswith("mr-watch-"):
        return child_unit(re.sub(r"-[0-9]*$", "", c[len("mr-watch-"):]))
    if c.startswith("one-pager-"):
        return "one-pager"
    if c.startswith("discover-"):
        return "discover"
    m = re.match(r"^((?:plan|implement)-P[0-9][0-9])", c)
    return m.group(1) if m else c


def phase_folder(phase):
    return {"plan": "plans", "implement": "implementation"}.get(phase, phase)


def brief_taskdir(own):
    p = Path(own)
    return str(p.parent) if p.name in ("discover", "plans", "implementation") else str(p)


def plan_dir(t, n):
    g = sorted(Path(t, "plans").glob(f"P{n}-*"))
    return g[0] if g and g[0].is_dir() else None


def scope_discoveries(t, n):
    scopes = Path(t, "discover", "SCOPES.md")
    if not scopes.is_file():
        return []
    ids = set()
    for row in re.findall(rf"^\|\s*P{n}\s*\|.*$", read(scopes), re.M):
        ids.update(re.findall(r"\bD[0-9][0-9]\b", row))
    return [posix(scopes)] + [posix(f) for i in sorted(ids) for f in sorted(Path(t, "discover").glob(f"{i}-*.md"))]


def plan_discoveries(t, d):
    if not d:
        return []
    names = set()
    for f in ("PLAN.md", "SPEC.md"):
        names.update(re.findall(r"D[0-9][0-9]-[a-z0-9-]+\.md", read(Path(d, f))))
    return [posix(Path(t, "discover", n)) for n in sorted(names) if Path(t, "discover", n).is_file()]


def unit_paths(t, u):
    t = posix(t)
    if u == "discover":
        return [f"{t}/discover/*"]
    if u.startswith("plan-P"):
        p = u[len("plan-P"):]
        return [f"{t}/plans/P{p}-*", f"{t}/plans/reviews/{u}-*", f"{t}/discover/D{p}-*",
                f"{t}/discover/OUT-OF-SCOPE.md"] + scope_discoveries(t, p) + plan_discoveries(t, plan_dir(t, p))
    if u.startswith("implement-P"):
        p = u[len("implement-P"):]
        return [f"{t}/implementation/P{p}-*", f"{t}/implementation/tests/{u}-*", f"{t}/implementation/mr/{u}-*",
                f"{t}/implementation/reviews/{u}-*", f"{t}/plans/P{p}-*", f"{t}/discover/D{p}-*",
                f"{t}/discover/OUT-OF-SCOPE.md"] + scope_discoveries(t, p) + plan_discoveries(t, plan_dir(t, p))
    if u.startswith("one-pager"):
        return [f"{t}/plans/ONE-PAGER.*"]
    return []


PATH_RE = re.compile(r"(?<![\w.~/$-])((?:~|\.\.?)?/[^\s`\"'<>()|,;]+|[A-Za-z]:[\\/][^\s`\"'<>()|,;]+)")


def handed_paths(base, text):
    home = os.path.expanduser("~")
    out = []
    for m in PATH_RE.findall(text or ""):
        p = m.split("#")[0].rstrip(".:")
        if p.startswith("~"):
            p = os.path.expanduser(p)
        elif not (p.startswith("/") or re.match(r"^[A-Za-z]:[\\/]", p)):
            p = os.path.join(base, p)
        p = real(p)
        if p not in ("/", posix(home)) and not re.fullmatch(r"[A-Za-z]:/?", p):
            out.append(p)
    return out


def record_handed(own, child, scope, prompt, extra=()):
    allow = sdir(own) / f"{child}.allow"
    named = handed_paths(scope, prompt) + list(extra)
    lines = set(x for x in read(allow).splitlines() if x) | set(named)
    for f in named:
        if "/handoffs/" in f and os.path.isfile(f):
            lines.update(handed_paths(scope, read(f)))
    write(allow, "\n".join(sorted(lines)) + "\n")


def claude_exe():
    exe = shutil.which("claude")
    if not exe:
        die("claude is not on PATH")
    if exe.lower().endswith((".cmd", ".bat")):
        return ["cmd.exe", "/d", "/c", exe]
    return [exe]


def wrap_shell(argv):
    runner = os.environ.get("TASK_SHELL")
    if not runner:
        return argv
    line = subprocess.list2cmdline(argv) if WINDOWS else shlex.join(argv)
    return [runner, "-c", line]


def child_env(own, child, wt, tdir, scope, units):
    env = {k: v for k, v in os.environ.items() if k not in STALE_ENV}
    env.update(TASK_CHILD=child, TASK_OWN=posix(own), TASK_WORKTREE=posix(wt), TASK_TRACKING_REPO=main_checkout(wt),
               TASK_DIR=posix(tdir), TASK_SCOPE=posix(scope), TASK_UNIT_PATHS=" ".join(units),
               TASK_SESSION_BACKEND=backend())
    return env


def prepare(own, child, mode_id, mode, wt):
    sd = sdir(own)
    prof, unit = child_profile(child), child_unit(child)
    tdir = brief_taskdir(own)
    kind = (PROFILES["profiles"].get(prof) or {}).get("brief", "unit")
    handoff = next((x for x in read(sd / f"{child}.allow").splitlines() if "/handoffs/" in x), "")
    units = [f"{posix(tdir)}/*"] if prof in ("coordinator", "orchestrator", "monitor") else unit_paths(tdir, unit)
    model = child_model()
    write(sd / f"{child}.plan", f"{backend()} claude {model}\n")
    ready, stop = sd / f"{child}.ready.json", sd / f"{child}.stop.json"
    start = [{"type": "command", "command": py_hook("hook_io.py", "save", ready)}]
    if kind != "none":
        start.append({"type": "command", "command": py_hook("hook_brief.py", tdir, unit, handoff)})
    stop_hooks = [{"type": "command", "command": py_hook("hook_io.py", "save", stop)}]
    if prof == "coordinator" and backend() == "interactive":
        stop_hooks.append({"type": "command", "asyncRewake": True,
                           "timeout": env_int("TASK_AWAIT_HOURS", 12) * 3600 + 60,
                           "command": py_hook("task_session.py", "await", Path(tdir, phase_folder(unit)))})
    settings = {"hooks": {
        "SessionStart": [{"hooks": start}],
        "PreToolUse": [{"hooks": [{"type": "command", "command": py_hook("child_guard.py", prof)},
                                  {"type": "command", "command": py_hook("image_guard.py")}]}],
        "Stop": [{"hooks": stop_hooks}]}}
    sf = sd / f"{child}.settings.json"
    write(sf, json.dumps(settings, indent=2) + "\n")
    ready.unlink(missing_ok=True)
    argv = claude_exe()
    argv += ["--session-id", mode_id, "-n", child] if mode == "new" else ["--resume", mode_id]
    argv += ["--model", model, "--permission-mode", os.environ.get("TASK_PERMISSION_MODE") or "bypassPermissions",
             "--add-dir", posix(wt), "--settings", posix(sf)]
    if (PROFILES["profiles"].get(prof) or {}).get("add_skills_dir"):
        argv += ["--add-dir", posix(SKILLS_DIR.parent)]
    return argv, tdir, units


def boot_interactive(own, child, scope, sid, mode, wt):
    sd = sdir(own)
    argv, tdir, units = prepare(own, child, sid, mode, wt)
    argv += ["--agents", json.dumps(json.loads((HERE / "agents.json").read_text(encoding="utf-8")),
                                    separators=(",", ":"))]
    env = child_env(own, child, wt, tdir, scope, units)
    st = host_state(own, child)
    end_window(own, child)
    log = sd / f"{child}.screen.log"
    log.unlink(missing_ok=True)
    ptyhost_argv = [sys.executable, str(HERE / "ptyhost.py"), "serve", str(st), scope, str(log), "40", "140", "--"]
    spawn_detached(ptyhost_argv + wrap_shell(argv), cwd=scope, env=env, log=str(sd / f"{child}.host.log"))
    answered_at = -1
    for _ in range(120):
        time.sleep(1)
        ready = sd / f"{child}.ready.json"
        if ready.is_file() and ready.stat().st_size:
            time.sleep(2)
            return True
        info = ptyhost.load_state(st)
        if info is None:
            continue
        if not ptyhost.alive(st):
            return False
        size = log.stat().st_size if log.exists() else 0
        if size != answered_at and TRUST.search(ptyhost.screen(st, 3000)):
            ptyhost.send(st, ptyhost.KEYS["Down"])
            time.sleep(0.3)
            ptyhost.send(st, ptyhost.KEYS["Enter"])
            answered_at = size
    return False


def inject(own, child, prompt, base):
    st = host_state(own, child)
    text = prompt.strip("\n")
    if "\n" in text:
        how = os.environ.get("TASK_INJECT") or ("file" if WINDOWS else "paste")
        if how == "file":
            loop = text.startswith("/loop ")
            msg = (f"Your instructions for this turn are in the file {posix(str(base) + '.prompt')}. Read all of it "
                   "and carry it out exactly as if it had been typed here.")
            text = ("/loop " + msg) if loop else msg
        else:
            ptyhost.paste(st, text)
            time.sleep(1)
            ptyhost.send(st, "\r")
            return
    ptyhost.send(st, text)
    time.sleep(1)
    ptyhost.send(st, "\r")


def render_log(own, child, turn, prompt, transcript, start):
    if not transcript or not os.path.isfile(transcript):
        return
    pf = sdir(own) / f"{child}.{turn}.prompt"
    r = subprocess.run([sys.executable, "-I", str(HERE / "sessionlog.py"), "md", transcript, f"{child} · turn {turn}",
                        "@" + str(pf), str(start)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode == 0:
        write(Path(own, "logs", f"{child}.{turn}.md"), r.stdout)


def blocked_result(own, child, turn, stall, where):
    return (f"STATUS: blocked\nREPORT: {posix(Path(own, 'logs', f'{child}.{turn}.md'))}\nNEEDS-HUMAN: 1/0\n"
            f"SKILLS: n/a (stalled)\nSUMMARY: no progress for {stall}s; {where}\n")


def turn_interactive(own, child, scope, prompt, base, sid, mode):
    sd = sdir(own)
    _, turn = base_parts(base)
    loop = prompt.startswith("/loop ")
    stall = stall_seconds(loop)
    wt = toplevel(own)
    st = host_state(own, child)
    record_handed(own, child, scope, prompt, [posix(str(base) + ".prompt")])
    plan_src = sd / f"{child}.plan"
    if not window_alive(own, child):
        if not boot_interactive(own, child, scope, sid, mode, wt):
            write(str(base) + ".result", ptyhost.screen(st) + "\n")
            write(str(base) + ".plan", read(plan_src))
            write(str(base) + ".exit", "1\n")
            return 1
    write(str(base) + ".plan", read(plan_src))
    tp = load_json(sd / f"{child}.ready.json").get("transcript_path") or ""
    start = line_count(tp) if tp else 0
    stopf = sd / f"{child}.stop.json"
    stopf.unlink(missing_ok=True)
    iter_from = start
    inject(own, child, prompt, base)
    last, prev = time.time(), -1
    attach = f"attach with: task_session.py attach {session_name(own)} {child}"
    while True:
        time.sleep(3)
        if stopf.is_file() and stopf.stat().st_size:
            time.sleep(1)
            stop = load_json(stopf)
            result = stop.get("last_assistant_message") or ""
            write(str(base) + ".result", result + "\n")
            tp = stop.get("transcript_path") or tp
            render_log(own, child, turn, prompt, tp, start)
            if loop and not re.search(r"^(STATUS|HANDOFF):", result, re.M) and wakeups_since(tp, iter_from):
                iter_from = line_count(tp)
                stopf.unlink(missing_ok=True)
                last = time.time()
                continue
            if final_status(result) not in ("done", "failed") and bg_running(stop):
                stopf.unlink(missing_ok=True)
                last, stall = time.time(), stall_seconds(True)
                continue
            write(str(base) + ".exit", "0\n")
            return 0
        if not window_alive(own, child):
            render_log(own, child, turn, prompt, tp, start)
            screen = ptyhost.screen(st)
            logf = Path(own, "logs", f"{child}.{turn}.md")
            write(logf, read(logf) + f"\n## Session ended unexpectedly; last screen\n\n```\n{screen}\n```\n")
            write(str(base) + ".result", screen + "\n")
            write(str(base) + ".exit", "1\n")
            return 1
        size = os.path.getsize(tp) if tp and os.path.isfile(tp) else 0
        now = time.time()
        if size != prev:
            prev, last = size, now
            render_log(own, child, turn, prompt, tp, start)
        elif now - last >= stall:
            write(str(base) + ".result", blocked_result(
                own, child, turn, stall, f"waiting in its session ({attach}); answer there, then run "
                                         "task_session.py repair on the parent folder"))
            write(str(base) + ".exit", "0\n")
            return 0


def turn_headless(own, child, scope, prompt, base, sid, mode):
    sd = sdir(own)
    _, turn = base_parts(base)
    wt = toplevel(own)
    record_handed(own, child, scope, prompt)
    prev_tp = load_json(sd / f"{child}.ready.json").get("transcript_path") or ""
    start = line_count(prev_tp) if mode == "resume" and prev_tp else 0
    argv, tdir, units = prepare(own, child, sid, mode, wt)
    argv += ["-p", "--output-format", "stream-json", "--verbose", "--agents", posix(HERE / "agents.json")]
    write(str(base) + ".plan", read(sd / f"{child}.plan"))
    text = prompt
    if text.startswith("/loop "):
        text = (text[len("/loop "):] + "\n\nThis turn runs headless, where /loop is not available: repeat the work "
                "above in this one turn, blocking with `task_session.py wait-any` between iterations, and end your "
                "reply only when it is finished, with the session-result block.")
    stream = Path(str(base) + ".stream.jsonl")
    stopf = sd / f"{child}.stop.json"
    stopf.unlink(missing_ok=True)
    kw = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}
    with open(stream, "wb") as out:
        p = subprocess.Popen(wrap_shell(argv), cwd=scope, env=child_env(own, child, wt, tdir, scope, units),
                             stdin=subprocess.PIPE, stdout=out, stderr=subprocess.STDOUT, **kw)
        write(headless_state(own, child), json.dumps({"pid": p.pid, "own": posix(own), "turn": turn}))
        p.stdin.write(text.encode("utf-8"))
        p.stdin.close()
        stall, last, prev, tp = stall_seconds(), time.time(), -1, ""
        while p.poll() is None:
            time.sleep(3)
            tp = tp or load_json(sd / f"{child}.ready.json").get("transcript_path") or ""
            size = (os.path.getsize(tp) if tp and os.path.isfile(tp) else 0) + stream.stat().st_size
            now = time.time()
            if size != prev:
                prev, last = size, now
                render_log(own, child, turn, prompt, tp, start)
            elif now - last >= stall:
                kill_pid(p.pid)
                p.wait()
                write(str(base) + ".result", blocked_result(
                    own, child, turn, stall, "the headless turn was stopped; read its log, then run the child again"))
                write(str(base) + ".exit", "0\n")
                headless_state(own, child).unlink(missing_ok=True)
                return 0
    headless_state(own, child).unlink(missing_ok=True)
    stop = load_json(stopf)
    result = stop.get("last_assistant_message") or ""
    if not result:
        for line in read(stream).splitlines():
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            if ev.get("type") == "result":
                result = ev.get("result") or ev.get("error") or json.dumps(ev)
    if not result:
        result = "\n".join(read(stream).splitlines()[-20:])
    write(str(base) + ".result", result + "\n")
    tp = stop.get("transcript_path") or tp
    render_log(own, child, turn, prompt, tp, start)
    write(str(base) + ".exit", f"{p.returncode or 0}\n")
    return p.returncode or 0


def new_id(idf):
    sid = str(uuid.uuid4())
    write(idf, sid + "\n")
    return sid


def turn_once(own, child, scope, prompt, how="auto"):
    own = real(own)
    sd = sdir(own)
    idf = sd / f"{child}.id"
    if read(idf).strip():
        sid, mode = read(idf).strip(), "resume"
        turn = int(read(sd / f"{child}.turn", "0").strip() or 0) + 1
        if how == "fresh":
            sid, mode = new_id(idf), "new"
        tp = load_json(sd / f"{child}.ready.json").get("transcript_path")
        if how == "auto" and tp and not scope_role(child) and not window_alive(own, child):
            r = subprocess.run([sys.executable, "-I", str(HERE / "child_context.py"), tp], capture_output=True, text=True, encoding="utf-8", errors="replace")
            try:
                ctx = int((r.stdout or "0").strip() or 0)
            except ValueError:
                ctx = 0
            limit = env_int("TASK_RESET_TOKENS", 120000)
            if ctx > limit:
                sid, mode = new_id(idf), "new"
                print(f"task-session: {child} carried {ctx} tokens, over TASK_RESET_TOKENS {limit}; "
                      "starting a fresh session", file=sys.stderr)
    else:
        sid, mode, turn = new_id(idf), "new", 1
    write(sd / f"{child}.turn", f"{turn}\n")
    write(sd / f"{child}.scope", posix(scope) + "\n")
    base = sd / f"{child}.{turn}"
    write(str(base) + ".prompt", prompt + "\n")
    write(str(base) + ".pid", f"{os.getpid()}\n")
    write(str(base) + ".state", "running\n")
    table(own)
    (turn_interactive if backend() == "interactive" else turn_headless)(own, child, scope, prompt, base, sid, mode)
    result = read(str(base) + ".result")
    status = final_status(result)
    if read(str(base) + ".exit", "1").strip() != "0" or (not status and not re.search(r"^HANDOFF: ", result, re.M)):
        status = "failed"
    status = status or "done"
    write(str(base) + ".state", status + "\n")
    if status != "blocked":
        end_window(own, child)
    table(own)
    return base


def table(own):
    rows = ["| Child | Session ID | Scope | Turns | Status | Result | Log |",
            "|-------|-----------|-------|-------|--------|--------|-----|"]
    sd = sdir(own)
    for idf in sorted(sd.glob("*.id")):
        child = idf.stem
        turn = read(sd / f"{child}.turn", "0").strip() or "0"
        state = read(sd / f"{child}.{turn}.state", "?").strip()
        m = re.search(r"^(SUMMARY|HANDOFF):.*$", read(sd / f"{child}.{turn}.result"), re.M)
        result = m.group(0)[:120].replace("|", "/") if m else "–"
        rows.append(f"| {child} | `{read(idf).strip()}` | `{read(sd / f'{child}.scope').strip()}` | {turn} | {state} | "
                    f"{result} | [{turn}](logs/{child}.{turn}.md) |")
    write(Path(own, "SESSIONS.md"), "\n".join(rows) + "\n")


def report(base, child):
    own = base.parent.parent
    _, turn = base_parts(base)
    state = read(str(base) + ".state").strip()
    print(f"CHILD: {child}")
    print(f"TURN: {turn}")
    print(f"STATE: {state}")
    print(f"EXIT: {read(str(base) + '.exit').strip()}")
    print(f"SCOPE: {read(sdir(own) / f'{child}.scope').strip()}")
    print(f"PLAN: {read(str(base) + '.plan').strip()}")
    print(f"LOG: {posix(Path(own, 'logs', base.name + '.md'))}")
    print(f"ATTACH: task_session.py attach {session_name(own)} {child}")
    result = read(str(base) + ".result")
    for line in result.splitlines():
        if RESULT_KEYS.match(line):
            print(line)
    if state == "failed":
        print("ERR: " + " ".join(result.strip().splitlines()[-3:])[:300])


def run(own, child, scope, prompt, how="auto"):
    validate_scope(own, scope)
    own = real(own)
    sdir(own).mkdir(parents=True, exist_ok=True)
    Path(own, "logs").mkdir(parents=True, exist_ok=True)
    while running_count(own) >= env_int("TASK_MAX_PARALLEL", 4) or window_count(own) >= env_int("TASK_MAX_WINDOWS", 8):
        time.sleep(5)
    base = turn_once(own, child, scope, prompt, how)
    tries = 0
    while read(str(base) + ".state").strip() == "failed":
        tries += 1
        if RATE.search(read(str(base) + ".result")) and tries <= 5:
            time.sleep(60 * tries)
            base = turn_once(own, child, scope, "The last step failed because of a temporary API rate limit, not a "
                             "bug. Retry exactly the step that failed, with no workaround; " + RESULT_BLOCK, "keep")
        elif tries <= 1:
            retry = prompt if prompt.startswith("/loop ") else "Continue from where you stopped. " + RESULT_BLOCK.capitalize()
            base = turn_once(own, child, scope, retry, "keep")
        else:
            break
    report(base, child)
    return base


def handoff(own, child, scope, purpose):
    validate_scope(own, scope)
    own = real(own)
    Path(own, "handoffs").mkdir(parents=True, exist_ok=True)
    nxt = int(read(sdir(own) / f"{child}.turn", "0").strip() or 0) + 1
    dest = posix(Path(own, "handoffs", f"{child}.{nxt}.md"))
    base = run(own, child, scope, "Write your handoff document, per the Handoffs section of task-rules, for the next "
               f"session, which will: {purpose}. Save it to {dest} and end your reply with the line HANDOFF: {dest}",
               "keep")
    m = re.search(r"^HANDOFF: *(.+)$", read(str(base) + ".result"), re.M)
    path = m.group(1).strip() if m else ""
    if path and os.path.isfile(path):
        if not same(path, dest):
            shutil.copyfile(path, dest)
        print(f"HANDOFF-COPY: {dest}")
        return 0
    print("HANDOFF-COPY: missing")
    return 1


def ended_unnoticed(own):
    out = []
    for b in turn_bases(own):
        state = read(str(b) + ".state").strip()
        if state == "running" or Path(str(b) + ".noticed").exists():
            continue
        child, turn = base_parts(b)
        out.append((child, turn, state))
    return out


def mark_noticed(own):
    for b in turn_bases(own):
        if read(str(b) + ".state").strip() != "running":
            Path(str(b) + ".noticed").touch()


def repair(own):
    own = real(own)
    sd = sdir(own)
    for b in turn_bases(own):
        child, turn = base_parts(b)
        f = Path(str(b) + ".state")
        stopf = sd / f"{child}.stop.json"
        if (stopf.is_file() and stopf.stat().st_size and stopf.stat().st_mtime > f.stat().st_mtime
                and read(sd / f"{child}.turn").strip() == turn):
            stop = load_json(stopf)
            result = stop.get("last_assistant_message") or ""
            status = final_status(result)
            if status and (status != "blocked" or not bg_running(stop)):
                write(str(b) + ".result", result + "\n")
                write(str(b) + ".exit", "0\n")
                write(f, status + "\n")
                if status != "blocked":
                    end_window(own, child)
                print(f"REPAIRED: {child} turn {turn} -> {status} (from its latest Stop)")
                continue
        if read(f).strip() == "running" and stale(b):
            write(f, "abandoned\n")
            print(f"REPAIRED: {child} turn {turn} -> abandoned (runner gone)")
    table(own)
    mark_noticed(own)


def await_children(own):
    try:
        sys.stdin.read()
    except (OSError, ValueError):
        pass
    sd = sdir(own)
    if not sd.is_dir():
        return 0
    pidf = sd / ".await.pid"
    me = str(os.getpid())
    write(pidf, me + "\n")
    deadline = time.time() + env_int("TASK_AWAIT_HOURS", 12) * 3600
    seen = 0
    while time.time() < deadline:
        if read(pidf).strip() != me:
            return 0
        ended = ended_unnoticed(own)
        if not ended:
            seen = 0
        elif not seen:
            seen = time.time()
        elif time.time() - seen >= env_int("TASK_AWAIT_GRACE", 30):
            for child, turn, _ in ended:
                Path(sd, f"{child}.{turn}.noticed").touch()
            lines = [f"Child turns ended under {own}:"] + [f"- {c} turn {t} {s}" for c, t, s in ended]
            lines.append("Run this /loop iteration now: repair, read SESSIONS.md, close out the ended turns, "
                         "and start the steps now due.")
            print("\n".join(lines), file=sys.stderr)
            return 2
        if not ended and running_count(own) == 0:
            return 0
        time.sleep(3)
    return 0


def wait_any(own, seconds=540):
    own = real(own)
    deadline = time.time() + seconds
    while True:
        ended = ended_unnoticed(own)
        if ended:
            for child, turn, state in ended:
                Path(sdir(own), f"{child}.{turn}.noticed").touch()
                print(f"ENDED: {child} turn {turn} {state}")
            table(own)
            return 0
        if running_count(own) == 0:
            print("NONE-RUNNING")
            return 0
        if time.time() >= deadline:
            print(f"TIMEOUT: still running after {seconds}s")
            return 3
        time.sleep(3)


def wait_all(own):
    own = real(own)
    while running_count(own) > 0:
        time.sleep(10)
    table(own)
    print(f"no running children under {own}")


def find_session(arg):
    if not HOSTS.is_dir():
        return []
    names = sorted(p.name for p in HOSTS.iterdir() if p.is_dir())
    if not arg:
        return names
    if os.path.isdir(arg):
        return [session_name(arg)] if session_name(arg) in names else []
    return [n for n in names if n == arg or n.startswith(arg)]


def list_cmd(arg=None):
    found = False
    for name in find_session(arg):
        for child, kind, _, info in live_children(HOSTS / name):
            found = True
            print(f"{name}  {child}  {kind}  pid {info.get('pid')}")
    if not found:
        print("NO-LIVE-CHILDREN")


def follow_log(info, child):
    own, turn = info.get("own"), info.get("turn")
    log = Path(own, "logs", f"{child}.{turn}.md")
    print(f"headless child; following {posix(log)} (Ctrl-C stops)")
    shown = 0
    try:
        while pid_alive(info.get("pid")):
            text = read(log)
            if len(text) > shown:
                sys.stdout.write(text[shown:])
                sys.stdout.flush()
                shown = len(text)
            time.sleep(2)
    except KeyboardInterrupt:
        pass


def attach_cmd(arg=None, child=None):
    sessions = find_session(arg)
    choices = [(n, c, k, f, i) for n in sessions for c, k, f, i in live_children(HOSTS / n)]
    if child:
        choices = [x for x in choices if x[1] == child]
    if not choices:
        die("no live child session matches; `task_session.py list` shows the live ones")
    if len(choices) > 1:
        for i, (n, c, k, _, _) in enumerate(choices, 1):
            print(f"{i}) {n}  {c}  ({k})")
        try:
            pick = int(input("attach to: ").strip())
            choice = choices[pick - 1]
        except (ValueError, IndexError, EOFError, KeyboardInterrupt):
            die("no child picked")
    else:
        choice = choices[0]
    name, c, kind, f, info = choice
    if kind == "headless":
        follow_log(info, c)
    else:
        print(f"attaching to {c} of {name}; Ctrl-] detaches")
        time.sleep(0.5)
        ptyhost.attach(f)


def session_cmd(wt):
    name = session_name(wt)
    host_dir(wt)
    print(f"SESSION: {name}")
    print(f"BACKEND: {backend()}")
    print(f"ATTACH: task_session.py attach {name}   (pick a child; Ctrl-] detaches)")
    print(f"LIST: task_session.py list {name}")


def route_cmd(child):
    print(f"PROFILE: {child_profile(child)}")
    print(f"UNIT: {child_unit(child)}")
    print(f"BACKEND: {backend()}")
    print(f"MODEL: {child_model()}")


def demangle(text):
    """Undo Git Bash (MSYS) argument conversion on Windows: a prompt starting with `/loop` arrives as
    `C:/Program Files/Git/loop`, and `/e/works/...` paths stay MSYS-style. Restore both."""
    if not WINDOWS or not text:
        return text
    text = re.sub(r"(^|\s)[A-Za-z]:/(?:Program Files/Git|msys64)(?:/usr)?(?=/[\w:-]+(?:\s|$))", r"\1", text)
    return re.sub(r"(^|[\s\"'=(])/([A-Za-z])/", lambda m: f"{m.group(1)}{m.group(2).upper()}:/", text)


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    if cmd in ("run", "handoff") and len(a) >= 4:
        a = a[:3] + [demangle(a[3])] + a[4:]
    if cmd == "run" and len(a) in (4, 5):
        run(*a)
    elif cmd == "handoff" and len(a) == 4:
        return handoff(*a)
    elif cmd == "wait" and len(a) == 1:
        wait_all(a[0])
    elif cmd == "wait-any" and len(a) in (1, 2):
        return wait_any(a[0], int(a[1]) if len(a) > 1 else 540)
    elif cmd == "await" and len(a) == 1:
        return await_children(a[0])
    elif cmd == "table" and len(a) == 1:
        table(real(a[0]))
    elif cmd == "session" and len(a) == 1:
        session_cmd(a[0])
    elif cmd == "list" and len(a) <= 1:
        list_cmd(*a)
    elif cmd == "attach" and len(a) <= 2:
        attach_cmd(*a)
    elif cmd == "repair" and len(a) == 1:
        repair(a[0])
    elif cmd == "route" and len(a) == 1:
        route_cmd(a[0])
    else:
        usage(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

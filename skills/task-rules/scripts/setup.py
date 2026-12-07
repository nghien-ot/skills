"""One-time setup of the task pipeline on this machine. The agent asks the user, then records the answers.

  setup.py check                         dependency report: one `DEP: <name> ok|missing|optional <detail>` line each,
                                         then CONFIG and READY (true when every required one is ok)
  setup.py backend <interactive|headless> record how child sessions run (asks first: some subscriptions do not
                                         allow headless use of the agent CLI)
  setup.py provider <host> <github|gitlab|manual>   pin a git host to a provider adapter
  setup.py pty                           install the Windows pseudo-terminal package (pywinpty) for this Python
  setup.py show                          print the recorded configuration

Config file: ~/.task-pipeline/config.json (TASK_PIPELINE_CONFIG overrides). It holds choices only, never tokens.
"""
import importlib.util
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import WINDOWS, config_path, die, find_browser, kv, load_config, posix, run, save_config, usage, which

BACKENDS = ("interactive", "headless")


def version(cmd):
    r = run(cmd, check=False)
    return (r.stdout or r.stderr).strip().splitlines()[0] if r.returncode == 0 and (r.stdout or r.stderr) else ""


def dep(name, ok, detail, required=True):
    print(f"DEP: {name} {'ok' if ok else ('missing' if required else 'optional')} {detail}".rstrip())
    return ok or not required


def check():
    ready = True
    ready &= dep("python", sys.version_info >= (3, 9), f"{sys.version.split()[0]} at {posix(sys.executable)} (3.9+)")
    ready &= dep("git", bool(which("git")), version(["git", "--version"]) or "install git")
    ready &= dep("agent-cli", bool(which("claude")), version(["claude", "--version"]) or "install the claude CLI")
    gh, glab = which("gh"), which("glab")
    dep("gh", bool(gh), version(["gh", "--version"]) or "needed for GitHub remotes", required=False)
    dep("glab", bool(glab), version(["glab", "--version"]) or "needed for GitLab remotes", required=False)
    backend = load_config().get("session_backend")
    if WINDOWS:
        has = importlib.util.find_spec("winpty") is not None
        if backend == "interactive":
            ready &= dep("pywinpty", has, "interactive sessions on Windows; run `setup.py pty`")
        else:
            dep("pywinpty", has, "only for the interactive backend; `setup.py pty`", required=False)
    dep("node", bool(which("node")), version(["node", "--version"]) or "for `npx skills` and diagram rendering",
        required=False)
    b = find_browser()
    dep("browser", bool(b), posix(b) if b else "Chrome, Chromium, Edge, or Brave for browser.py and diagrams",
        required=False)
    dep("tmux", bool(which("tmux")), "not needed: sessions run under ptyhost.py", required=False)
    kv("CONFIG", posix(config_path()))
    kv("BACKEND", backend or "unset (ask the user, then `setup.py backend <interactive|headless>`)")
    kv("READY", bool(ready and backend in BACKENDS))


def set_backend(name):
    if name not in BACKENDS:
        usage(__doc__)
    cfg = load_config()
    cfg["session_backend"] = name
    save_config(cfg)
    kv("BACKEND", name)
    if name == "interactive" and WINDOWS and importlib.util.find_spec("winpty") is None:
        print("NEXT: run `setup.py pty` to install pywinpty, which interactive sessions need on Windows")


def set_provider(host, kind):
    if kind not in ("github", "gitlab", "manual"):
        usage(__doc__)
    cfg = load_config()
    cfg.setdefault("providers", {})[host.lower()] = kind
    save_config(cfg)
    kv("PROVIDER", f"{host.lower()} -> {kind}")


def pty():
    if not WINDOWS:
        print("PTY: built in on this OS; nothing to install")
        return
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--user", "pywinpty"])
    if r.returncode:
        die("pip install pywinpty failed")
    kv("PTY", "pywinpty installed")


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    if cmd == "check" and not a:
        check()
    elif cmd == "backend" and len(a) == 1:
        set_backend(a[0])
    elif cmd == "provider" and len(a) == 2:
        set_provider(*a)
    elif cmd == "pty" and not a:
        pty()
    elif cmd == "show" and not a:
        print(open(config_path(), encoding="utf-8").read() if config_path().exists() else "{}")
    else:
        usage(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

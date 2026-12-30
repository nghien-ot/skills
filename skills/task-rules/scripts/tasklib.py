import contextlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
HERE = Path(__file__).resolve().parent
SKILLS_ROOT = HERE.parent.parent


def die(msg, code=1):
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(code)


def usage(doc, code=2):
    print((doc or "").strip("\n"), file=sys.stderr)
    sys.exit(code)


def kv(key, value):
    print(f"{key}: {value}", flush=True)


def posix(p):
    return Path(p).as_posix() if p else ""


def real(p):
    if not p:
        return ""
    return posix(os.path.realpath(os.path.expanduser(str(p))))


def same_path(a, b):
    a, b = real(a), real(b)
    return a.lower() == b.lower() if WINDOWS else a == b


def is_under(path, root):
    path, root = real(path), real(root)
    if not root:
        return False
    if WINDOWS:
        path, root = path.lower(), root.lower()
    return path == root or path.startswith(root.rstrip("/") + "/")


def run(args, cwd=None, check=True, input=None, env=None, quiet=False):
    try:
        r = subprocess.run([str(a) for a in args], cwd=str(cwd) if cwd else None, input=input, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except FileNotFoundError:
        if check:
            die(f"command not found: {args[0]}")
        return subprocess.CompletedProcess(args, 127, "", f"command not found: {args[0]}")
    if check and r.returncode != 0:
        if not quiet:
            sys.stderr.write(r.stderr)
        die(f"{' '.join(str(a) for a in args[:3])} failed (exit {r.returncode})")
    return r


def out(args, cwd=None, check=True, input=None):
    return run(args, cwd=cwd, check=check, input=input).stdout.strip()


def git(*args, cwd=None, check=True, input=None):
    return out(["git", *args], cwd=cwd, check=check, input=input)


def git_ok(*args, cwd=None):
    return run(["git", *args], cwd=cwd, check=False).returncode == 0


def toplevel(path="."):
    r = run(["git", "-C", str(path), "rev-parse", "--show-toplevel"], check=False)
    return real(r.stdout.strip()) if r.returncode == 0 else ""


def common_dir(path="."):
    r = run(["git", "-C", str(path), "rev-parse", "--path-format=absolute", "--git-common-dir"], check=False)
    return real(r.stdout.strip()) if r.returncode == 0 else ""


def main_checkout(path="."):
    c = common_dir(path)
    if not c:
        die(f"not inside a git repo: {path}")
    return posix(Path(c).parent)


def workspace_root(path="."):
    """Where worktrees, shared clones and evidence live. Default: next to the main checkout.
    A tracking repo can override with `git config task.workspaceRoot <dir>` (relative = inside the main checkout)."""
    mc = Path(main_checkout(path))
    r = run(["git", "-C", str(mc), "config", "--get", "task.workspaceRoot"], check=False)
    v = (r.stdout or "").strip()
    if v:
        root = Path(v) if Path(v).is_absolute() else mc / v
        root.mkdir(parents=True, exist_ok=True)
        return posix(root)
    return posix(mc.parent)


def remote_name():
    return os.environ.get("TASK_REMOTE", "origin")


def default_branch(cwd="."):
    rem = remote_name()
    r = run(["git", "-C", str(cwd), "symbolic-ref", "--quiet", "--short", f"refs/remotes/{rem}/HEAD"], check=False)
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip().split("/", 1)[-1]
    r = run(["git", "-C", str(cwd), "remote", "show", rem], check=False)
    for line in r.stdout.splitlines():
        if "HEAD branch:" in line:
            name = line.split(":", 1)[1].strip()
            if name and name != "(unknown)":
                return name
    for name in ("main", "master", "trunk", "develop"):
        if git_ok("-C", str(cwd), "show-ref", "--verify", "--quiet", f"refs/remotes/{rem}/{name}"):
            return name
    return ""


def current_branch(cwd="."):
    return git("-C", str(cwd), "branch", "--show-current", check=False)


def commit_msg(msg):
    if "[ai-assisted]" in msg or "[ai:y]" in msg:
        return msg
    prefix = os.environ.get("TASK_COMMIT_PREFIX", "[ai-assisted]")
    return f"{prefix} {msg}".strip()


def fallback_persona():
    return os.environ.get("TASK_FALLBACK_PERSONA", "backend")


def no_push():
    return os.environ.get("TASK_NO_PUSH", "0") == "1"


def cache_dir(name):
    base = os.environ.get("TASK_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    d = Path(base) / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def config_path():
    return Path(os.environ.get("TASK_PIPELINE_CONFIG")
                or os.path.join(os.path.expanduser("~"), ".task-pipeline", "config.json"))


def load_config():
    try:
        return json.loads(config_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def save_config(data):
    p = config_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, p)


def setting(key, env, default=None):
    if os.environ.get(env):
        return os.environ[env]
    return load_config().get(key, default)


@contextlib.contextmanager
def dir_lock(path, tries=600, delay=0.5, stale_after=900):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    while True:
        try:
            path.mkdir()
            break
        except FileExistsError:
            try:
                if time.time() - path.stat().st_mtime > stale_after:
                    path.rmdir()
                    continue
            except OSError:
                pass
            n += 1
            if n >= tries:
                die(f"lock {posix(path)} held for {int(tries * delay)}s")
            time.sleep(delay)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            path.rmdir()


def record_created(path):
    own, child = os.environ.get("TASK_OWN"), os.environ.get("TASK_CHILD")
    if not (own and child) or not Path(own, ".sessions").is_dir():
        return
    with open(Path(own, ".sessions", f"{child}.allow"), "a", encoding="utf-8") as f:
        f.write(real(path) + "\n")


def py_cmd():
    return [sys.executable]


def which(name):
    return shutil.which(name)


def rmtree(path):
    def onerr(func, p, _):
        with contextlib.suppress(OSError):
            os.chmod(p, 0o700)
            func(p)
    if Path(path).exists():
        shutil.rmtree(path, onerror=onerr)


def read(path, default=""):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return default


def write(path, text):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8", newline="\n")


def pid_alive(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if WINDOWS:
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)
        if not h:
            return False
        code = ctypes.c_ulong()
        ok = k.GetExitCodeProcess(h, ctypes.byref(code))
        k.CloseHandle(h)
        return bool(ok) and code.value == 259
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def kill_pid(pid):
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return
    if WINDOWS:
        run(["taskkill", "/PID", str(pid), "/T", "/F"], check=False)
    else:
        with contextlib.suppress(OSError):
            os.kill(pid, 15)


def spawn_detached(args, cwd=None, env=None, log=None):
    kw = {}
    if WINDOWS:
        # CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW. Not DETACHED_PROCESS: Windows ignores
        # CREATE_NO_WINDOW alongside it, and a console-less process that later starts or
        # allocates a console (pywinpty, git, bash) opens a visible window or terminal tab.
        kw["creationflags"] = 0x00000200 | 0x08000000
    else:
        kw["start_new_session"] = True
    stdout = open(log, "ab") if log else subprocess.DEVNULL
    p = subprocess.Popen([str(a) for a in args], cwd=str(cwd) if cwd else None, env=env,
                         stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.STDOUT, **kw)
    return p.pid


def browser_candidates():
    home = Path.home()
    if WINDOWS:
        roots = [os.environ.get(k) for k in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
        rel = ["Google/Chrome/Application/chrome.exe", "Chromium/Application/chrome.exe",
               "Microsoft/Edge/Application/msedge.exe", "BraveSoftware/Brave-Browser/Application/brave.exe"]
        found = [str(Path(r, x)) for r in roots if r for x in rel]
        pw = Path(os.environ.get("LOCALAPPDATA") or home, "ms-playwright")
        found += [str(p) for p in sorted(pw.glob("chromium-*/chrome-win*/chrome.exe"), reverse=True)]
        return found
    if sys.platform == "darwin":
        apps = ["Google Chrome for Testing", "Google Chrome", "Chromium", "Microsoft Edge", "Brave Browser"]
        found = [f"/Applications/{a}.app/Contents/MacOS/{a}" for a in apps]
        pw = home / "Library/Caches/ms-playwright"
        found += [str(p) for p in sorted(pw.glob("chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium"),
                                         reverse=True)]
        found += [str(p) for p in sorted(pw.glob("chromium-*/chrome-mac*/Google Chrome for Testing.app/Contents/MacOS/"
                                                 "Google Chrome for Testing"), reverse=True)]
        return found
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser"]
    found = [w for w in (shutil.which(n) for n in names) if w]
    found += [str(p) for p in sorted((home / ".cache/ms-playwright").glob("chromium-*/chrome-linux*/chrome"),
                                     reverse=True)]
    return found


def find_browser():
    for env in ("TASK_BROWSER", "PUPPETEER_EXECUTABLE_PATH", "CHROME_PATH"):
        if os.environ.get(env) and os.path.isfile(os.environ[env]):
            return os.environ[env]
    return next((c for c in browser_candidates() if os.path.isfile(c)), None)


def doc_usage(module_doc):
    def _usage():
        usage(module_doc)
    return _usage


def utf8_stdio():
    for s in (sys.stdout, sys.stderr):
        with contextlib.suppress(Exception):
            s.reconfigure(encoding="utf-8", errors="replace")


utf8_stdio()

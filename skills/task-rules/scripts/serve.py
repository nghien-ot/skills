"""Serve an HTML file on localhost, print its full URL, and hand back the answer the user sends from it.

  serve.py <file.html> [root]          print http://127.0.0.1:<port>/<path-under-root>; clears the page's old answers
  serve.py wait <file.html> [seconds]  block until the user sends an answer from that page, print it, exit 0
                                       (exit 3 when the seconds run out; no seconds waits without limit)
  serve.py stop [root]                 stop the server for <root>, or every server with no root
  serve.py open <url>                  open the URL in the default browser (any OS)

The root defaults to the git toplevel holding the file, else its folder, so its relative links resolve.
One view_server.py per root, bound to 127.0.0.1 and reused while it answers; state in ~/.cache/task-serve
(TASK_SERVE_DIR overrides).
"""
import hashlib
import os
import socket
import sys
import time
import urllib.parse
import urllib.request
import webbrowser
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import die, kill_pid, spawn_detached, toplevel, usage

HERE = Path(__file__).resolve().parent
STATE = Path(os.environ.get("TASK_SERVE_DIR") or Path.home() / ".cache" / "task-serve")
ANSWERS = STATE / "answers"


def key(path):
    return hashlib.sha1(os.path.realpath(path).encode()).hexdigest()[:12]


def alive(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/__ping", timeout=2) as r:
            return r.read().decode() == "task-view"
    except Exception:
        return False


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def start(root):
    rec = STATE / key(root)
    if rec.is_file():
        parts = rec.read_text(encoding="utf-8").split(" ", 2)
        if len(parts) >= 2 and alive(parts[0]):
            return parts[0]
        if len(parts) >= 2:
            kill_pid(parts[1])
    port = str(free_port())
    pid = spawn_detached([sys.executable, str(HERE / "view_server.py"), port, root, str(ANSWERS)],
                         log=str(rec) + ".log")
    rec.write_text(f"{port} {pid} {root}", encoding="utf-8")
    for _ in range(40):
        if alive(port):
            return port
        time.sleep(0.25)
    die(f"server for {root} did not start; see {rec}.log")


def stop(root=None):
    target = os.path.realpath(root) if root else None
    for rec in STATE.iterdir():
        if not rec.is_file() or rec.suffix == ".log":
            continue
        parts = rec.read_text(encoding="utf-8").split(" ", 2)
        if len(parts) < 3 or (target and os.path.normcase(parts[2]) != os.path.normcase(target)):
            continue
        kill_pid(parts[1])
        rec.unlink(missing_ok=True)
        Path(str(rec) + ".log").unlink(missing_ok=True)
        print(f"stopped {parts[2]}")


def wait(page, limit=0):
    if not os.path.isfile(page):
        die(f"no such file: {page}")
    k, started = key(page), time.time()
    while True:
        found = sorted(p for p in ANSWERS.glob(f"{k}.*") if not p.name.endswith(".tmp"))
        if found:
            sys.stdout.write(found[0].read_text(encoding="utf-8"))
            found[0].unlink(missing_ok=True)
            return 0
        if limit and time.time() - started >= limit:
            print(f"NO ANSWER after {limit}s", file=sys.stderr)
            return 3
        time.sleep(1)


def serve(file, root=None):
    if not os.path.isfile(file):
        die(f"no such file: {file}")
    file = os.path.realpath(file)
    root = os.path.realpath(root or toplevel(os.path.dirname(file)) or os.path.dirname(file))
    rel = os.path.relpath(file, root)
    if rel.startswith(".."):
        die(f"{file} is not under {root}")
    for old in ANSWERS.glob(f"{key(file)}.*"):
        old.unlink(missing_ok=True)
    port = start(root)
    print(f"http://127.0.0.1:{port}/{urllib.parse.quote(Path(rel).as_posix())}")


def main(argv):
    ANSWERS.mkdir(parents=True, exist_ok=True)
    if not argv:
        usage(__doc__)
    if argv[0] == "stop":
        stop(argv[1] if len(argv) > 1 else None)
    elif argv[0] == "wait":
        if len(argv) < 2:
            usage(__doc__)
        return wait(argv[1], int(argv[2]) if len(argv) > 2 else 0)
    elif argv[0] == "open":
        if len(argv) != 2:
            usage(__doc__)
        webbrowser.open(argv[1])
        print(f"OPENED: {argv[1]}")
    else:
        serve(argv[0], argv[1] if len(argv) > 1 else None)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""Host one interactive program in a pseudo-terminal, detached from every window, so a person can attach to
it later, the way a tmux window works. Runs on Linux and macOS (the standard pty module) and on Windows
(ConPTY through the pywinpty package: `py -3 -m pip install pywinpty`).

  ptyhost.py serve  <state.json> <cwd> <log> <rows> <cols> -- <command...>   run the host (task_session.py starts it detached)
  ptyhost.py send   <state.json> <text>       type text into the program
  ptyhost.py key    <state.json> <key>...     press keys: Enter Down Up Left Right Esc Tab C-c
  ptyhost.py paste  <state.json> <text>       paste multi-line text (bracketed paste), without submitting it
  ptyhost.py screen <state.json> [bytes]      recent output, escape sequences stripped (works after the program ends)
  ptyhost.py alive  <state.json>              exit 0 while the program runs, 1 once it has ended
  ptyhost.py kill   <state.json>              end the program and its host
  ptyhost.py attach <state.json>              show the program live and type into it; Ctrl-] detaches

The host listens on 127.0.0.1 only, on a random port, and every request must carry the random token stored in
the state file, which only the current user can read. The raw output goes to <log>, capped at 8 MB.
"""
import hmac
import json
import os
import re
import secrets
import shutil
import socket
import sys
import threading
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import WINDOWS, die, kill_pid, pid_alive, usage

KEYS = {"Enter": "\r", "Down": "\x1b[B", "Up": "\x1b[A", "Right": "\x1b[C", "Left": "\x1b[D", "Esc": "\x1b",
        "Tab": "\t", "C-c": "\x03", "BSpace": "\x7f"}
DETACH = b"\x1d"
LOG_CAP = 8 * 1024 * 1024
TOKEN = re.compile(r"\x1b\[([0-9;:?<=>]*)[ -/]*([@-~])|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[PX^_][^\x1b]*\x1b\\"
                   r"|\x1b[()][0-9A-Za-z]|\x1b[=>78DEHMNOZc]|\r\n|\n|\r")


def strip_ansi(text):
    lines, line, col = [], [], 0

    def put(s):
        nonlocal col
        for ch in s:
            if col < len(line):
                line[col] = ch
            else:
                line.extend(" " * (col - len(line)))
                line.append(ch)
            col += 1

    def newline(at=0):
        nonlocal line, col
        lines.append("".join(line).rstrip())
        line, col = [], at

    pos = 0
    for m in TOKEN.finditer(text):
        put(text[pos:m.start()])
        pos = m.end()
        tok, final = m.group(0), m.group(2)
        if tok in ("\r\n", "\n"):
            newline()
        elif tok == "\r":
            col = 0
        elif final:
            nums = [int(x) if x.isdigit() else 0 for x in (m.group(1) or "").split(";")]
            n = nums[0] or 1
            if final == "C":
                col += n
            elif final == "D":
                col = max(0, col - n)
            elif final == "G":
                col = n - 1
            elif final == "K" and nums[0] == 0:
                del line[col:]
            elif final in "Hf":
                newline((nums[1] - 1) if len(nums) > 1 and nums[1] else 0)
            elif final in "ABEFd":
                newline()
    put(text[pos:])
    newline()
    return "\n".join(ln for ln in lines if ln.strip())


class PosixPty:
    def __init__(self, argv, cwd, env, rows, cols):
        import fcntl
        import struct
        import subprocess
        import termios
        self._fcntl, self._struct, self._termios = fcntl, struct, termios
        self.master, slave = os.openpty()
        self._size(slave, rows, cols)

        def child_setup():
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        self.proc = subprocess.Popen(argv, cwd=cwd, env=env, stdin=slave, stdout=slave, stderr=slave,
                                     preexec_fn=child_setup, close_fds=True)
        os.close(slave)
        self.pid = self.proc.pid

    def _size(self, fd, rows, cols):
        self._fcntl.ioctl(fd, self._termios.TIOCSWINSZ, self._struct.pack("HHHH", rows, cols, 0, 0))

    def read(self):
        try:
            return os.read(self.master, 65536)
        except OSError:
            return b""

    def write(self, data):
        os.write(self.master, data)

    def resize(self, rows, cols):
        self._size(self.master, rows, cols)

    def wait(self):
        return self.proc.wait()

    def kill(self):
        import signal
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            time.sleep(2)
            os.killpg(self.proc.pid, signal.SIGKILL)
        except OSError:
            pass


class WindowsPty:
    def __init__(self, argv, cwd, env, rows, cols):
        try:
            from winpty import PtyProcess
        except ImportError:
            die("the interactive backend on Windows needs pywinpty: py -3 -m pip install pywinpty")
        exe = shutil.which(argv[0]) or argv[0]
        if exe.lower().endswith((".cmd", ".bat")):
            argv = ["cmd.exe", "/d", "/c", exe] + list(argv[1:])
        else:
            argv = [exe] + list(argv[1:])
        self.proc = PtyProcess.spawn(argv, cwd=cwd, env=env, dimensions=(rows, cols))
        self.pid = self.proc.pid

    def read(self):
        while True:
            try:
                data = self.proc.read(65536)
            except EOFError:
                return b""
            if data:
                return data.encode("utf-8", "replace") if isinstance(data, str) else data
            if not self.proc.isalive():
                return b""
            time.sleep(0.05)

    def write(self, data):
        self.proc.write(data.decode("utf-8", "replace"))

    def resize(self, rows, cols):
        self.proc.setwinsize(rows, cols)

    def wait(self):
        while self.proc.isalive():
            time.sleep(0.5)
        return self.proc.exitstatus

    def kill(self):
        kill_pid(self.pid)
        try:
            self.proc.terminate(force=True)
        except Exception:
            pass


def write_state(path, data):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(data), encoding="utf-8")
    if not WINDOWS:
        os.chmod(tmp, 0o600)
    os.replace(tmp, path)


def load_state(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


class Host:
    def __init__(self, state, cwd, log, rows, cols, argv):
        self.state_path, self.log_path = Path(state), Path(log)
        self.rows, self.cols = rows, cols
        self.clients, self.lock = [], threading.Lock()
        self.tail = bytearray()
        self.token = secrets.token_hex(24)
        self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server.bind(("127.0.0.1", 0))
        self.server.listen(8)
        env = dict(os.environ, TASK_PTY_STATE=str(Path(state).resolve()))
        self.pty = (WindowsPty if WINDOWS else PosixPty)(argv, cwd, env, rows, cols)
        self.state = {"port": self.server.getsockname()[1], "token": self.token, "pid": os.getpid(),
                      "child_pid": self.pty.pid, "started": int(time.time()), "exit": None, "log": str(log)}
        write_state(self.state_path, self.state)

    def record(self, data):
        self.tail += data
        if len(self.tail) > 262144:
            del self.tail[:len(self.tail) - 262144]
        try:
            if self.log_path.exists() and self.log_path.stat().st_size > LOG_CAP:
                keep = self.log_path.read_bytes()[-LOG_CAP // 8:]
                self.log_path.write_bytes(keep)
            with open(self.log_path, "ab") as f:
                f.write(data)
        except OSError:
            pass

    def pump(self):
        while True:
            data = self.pty.read()
            if not data:
                break
            self.record(data)
            with self.lock:
                for c in list(self.clients):
                    try:
                        c.sendall(data)
                    except OSError:
                        self.clients.remove(c)

    def accept(self):
        while True:
            try:
                conn, _ = self.server.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(conn,), daemon=True).start()

    def handle(self, conn):
        try:
            head = b""
            while not head.endswith(b"\n") and len(head) < 1 << 22:
                chunk = conn.recv(65536)
                if not chunk:
                    return
                head += chunk
            req = json.loads(head.decode("utf-8"))
            if not hmac.compare_digest(str(req.get("token", "")), self.token):
                conn.sendall(b"denied\n")
                return
            op = req.get("op")
            if op == "send":
                self.pty.write(req.get("data", "").encode("utf-8"))
                conn.sendall(b"ok\n")
            elif op == "kill":
                conn.sendall(b"ok\n")
                self.pty.kill()
            elif op == "attach":
                self.attach(conn, int(req.get("rows") or self.rows), int(req.get("cols") or self.cols))
        except (OSError, ValueError):
            pass
        finally:
            try:
                conn.close()
            except OSError:
                pass

    def attach(self, conn, rows, cols):
        conn.sendall(b"\x1b[2J\x1b[H")
        if (rows, cols) == (self.rows, self.cols):
            self.pty.resize(rows, max(cols - 1, 20))
            time.sleep(0.1)
        self.pty.resize(rows, cols)
        self.rows, self.cols = rows, cols
        with self.lock:
            self.clients.append(conn)
        try:
            while True:
                data = conn.recv(4096)
                if not data:
                    break
                self.pty.write(data)
        finally:
            with self.lock:
                if conn in self.clients:
                    self.clients.remove(conn)

    def serve(self):
        threading.Thread(target=self.accept, daemon=True).start()
        reader = threading.Thread(target=self.pump, daemon=True)
        reader.start()
        code = self.pty.wait()
        reader.join(timeout=5)
        self.state["exit"] = code if code is not None else -1
        write_state(self.state_path, self.state)
        self.server.close()


def request(state_path, op, **kw):
    st = load_state(state_path)
    if not st or st.get("exit") is not None:
        return None
    try:
        with socket.create_connection(("127.0.0.1", st["port"]), timeout=10) as s:
            s.sendall((json.dumps(dict(kw, token=st["token"], op=op)) + "\n").encode("utf-8"))
            return s.recv(64).decode("utf-8", "replace").strip()
    except OSError:
        return None


def alive(state_path):
    st = load_state(state_path)
    return bool(st) and st.get("exit") is None and pid_alive(st.get("pid"))


def send(state_path, text):
    return request(state_path, "send", data=text) == "ok"


def paste(state_path, text):
    return send(state_path, "\x1b[200~" + text.replace("\r\n", "\n").replace("\n", "\r") + "\x1b[201~")


def screen(state_path, size=6000):
    st = load_state(state_path)
    log = Path(st["log"]) if st else None
    if not log or not log.is_file():
        return ""
    with open(log, "rb") as f:
        f.seek(0, 2)
        f.seek(max(0, f.tell() - size))
        return strip_ansi(f.read().decode("utf-8", "replace"))


def kill(state_path):
    st = load_state(state_path)
    if not st:
        return
    request(state_path, "kill")
    for _ in range(20):
        if not pid_alive(st.get("pid")):
            return
        time.sleep(0.25)
    kill_pid(st.get("child_pid"))
    kill_pid(st.get("pid"))


def term_size():
    s = shutil.get_terminal_size((120, 40))
    return s.lines, s.columns


def attach(state_path):
    st = load_state(state_path)
    if not st or not alive(state_path):
        die("that session is not running")
    rows, cols = term_size()
    sock = socket.create_connection(("127.0.0.1", st["port"]))
    sock.sendall((json.dumps({"token": st["token"], "op": "attach", "rows": rows, "cols": cols}) + "\n").encode())
    out = sys.stdout.buffer
    done = threading.Event()

    def show():
        try:
            while True:
                data = sock.recv(65536)
                if not data:
                    break
                out.write(data)
                out.flush()
        except OSError:
            pass
        done.set()

    threading.Thread(target=show, daemon=True).start()
    (attach_windows if WINDOWS else attach_posix)(sock, done)
    try:
        sock.close()
    except OSError:
        pass
    out.write(b"\x1b[0m\r\n[detached]\r\n")
    out.flush()


def attach_posix(sock, done):
    import select
    import termios
    import tty
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    tty.setraw(fd)
    try:
        while not done.is_set():
            r, _, _ = select.select([fd], [], [], 0.2)
            if fd in r:
                data = os.read(fd, 4096)
                if not data or DETACH in data:
                    break
                sock.sendall(data)
    except OSError:
        pass
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def attach_windows(sock, done):
    import ctypes
    from ctypes import wintypes
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    hin, hout = k32.GetStdHandle(-10), k32.GetStdHandle(-11)
    old_in, old_out = wintypes.DWORD(), wintypes.DWORD()
    k32.GetConsoleMode(hin, ctypes.byref(old_in))
    k32.GetConsoleMode(hout, ctypes.byref(old_out))
    k32.SetConsoleOutputCP(65001)
    k32.SetConsoleMode(hout, old_out.value | 0x0004 | 0x0001)
    k32.SetConsoleMode(hin, 0x0200 | 0x0080)
    buf = ctypes.create_unicode_buffer(1024)
    n = wintypes.DWORD()
    try:
        while not done.is_set():
            if k32.WaitForSingleObject(hin, 200) != 0:
                continue
            if not k32.ReadConsoleW(hin, buf, 1024, ctypes.byref(n), None):
                break
            data = buf[:n.value].encode("utf-8")
            if DETACH in data:
                break
            if data:
                sock.sendall(data)
    except OSError:
        pass
    finally:
        k32.SetConsoleMode(hin, old_in.value)
        k32.SetConsoleMode(hout, old_out.value)


def main(argv):
    if len(argv) < 2:
        usage(__doc__)
    cmd, state = argv[0], argv[1]
    if cmd == "serve":
        if "--" not in argv or len(argv) < 7:
            usage(__doc__)
        i = argv.index("--")
        cwd, log, rows, cols = argv[2], argv[3], int(argv[4]), int(argv[5])
        Host(state, cwd, log, rows, cols, argv[i + 1:]).serve()
    elif cmd == "send" and len(argv) == 3:
        return 0 if send(state, argv[2]) else 1
    elif cmd == "paste" and len(argv) == 3:
        return 0 if paste(state, argv[2]) else 1
    elif cmd == "key" and len(argv) >= 3:
        for k in argv[2:]:
            if k not in KEYS:
                die(f"unknown key {k}; known: {' '.join(KEYS)}")
            send(state, KEYS[k])
            time.sleep(0.2)
    elif cmd == "screen":
        print(screen(state, int(argv[2]) if len(argv) > 2 else 6000))
    elif cmd == "alive":
        return 0 if alive(state) else 1
    elif cmd == "kill":
        kill(state)
    elif cmd == "attach":
        attach(state)
    else:
        usage(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

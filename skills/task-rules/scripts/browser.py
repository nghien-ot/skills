"""The task browser: a local Chrome, Chromium, Edge, or Brave with its own profile and a debugging port, driven
over the DevTools protocol with the standard library only. It never touches the user's everyday profile.

  browser.py start                     start the task browser if it is not running; print BROWSER/PORT/DATA_DIR
  browser.py login [<url>]             open a sign-in page (default TASK_BROWSER_LOGIN_URL) for the user to sign in once
  browser.py open <url>                open <url> in a new tab, which becomes the attached tab; print TARGET/URL/TITLE
  browser.py shot <out.png> [--full]   screenshot of the attached tab (viewport, or the full page)
  browser.py eval <js>                 evaluate a JavaScript expression in the attached tab; print the JSON result
  browser.py console <seconds> [--reload]  collect console messages and uncaught errors for that long
  browser.py devtools                  open DevTools for the attached tab in a new tab of the task browser; print its URL
  browser.py tabs                      list open tabs
  browser.py close                     close the attached tab
  browser.py stop                      close the task browser

Env: TASK_BROWSER (a browser executable), TASK_BROWSER_DIR (default ~/.cache/task-browser/profile),
     TASK_BROWSER_PORT (default 9333), TASK_BROWSER_LOGIN_URL.
The debugging port listens on 127.0.0.1 only, and any local process can drive it: the profile holds the signed-in
session, so keep it a dedicated test account, never a personal or production one.
"""
import base64
import json
import os
import socket
import struct
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import cache_dir, die, find_browser, kill_pid, kv, posix, read, spawn_detached, usage, write

PORT = int(os.environ.get("TASK_BROWSER_PORT") or 9333)
BASE = f"http://127.0.0.1:{PORT}"
DATA = Path(os.environ.get("TASK_BROWSER_DIR") or Path.home() / ".cache" / "task-browser" / "profile")
STATE = Path(cache_dir("task-browser")) / "state.json"


def http(path, method="GET"):
    req = urllib.request.Request(BASE + path, method=method)
    with urllib.request.urlopen(req, timeout=5) as r:
        body = r.read().decode("utf-8", "replace")
    try:
        return json.loads(body)
    except ValueError:
        return body


def up():
    try:
        http("/json/version")
        return True
    except Exception:
        return False


def state():
    try:
        return json.loads(read(STATE) or "{}")
    except ValueError:
        return {}


def ensure():
    if up():
        return
    exe = find_browser()
    if not exe:
        die("no Chrome, Chromium, Edge, or Brave found; install one or set TASK_BROWSER to its executable "
            "(`npx playwright install chromium` also works)")
    DATA.mkdir(parents=True, exist_ok=True)
    pid = spawn_detached([exe, f"--user-data-dir={DATA}", f"--remote-debugging-port={PORT}",
                          "--remote-debugging-address=127.0.0.1", "--no-first-run", "--no-default-browser-check",
                          "about:blank"])
    st = state()
    st["pid"] = pid
    write(STATE, json.dumps(st))
    for _ in range(60):
        if up():
            return
        time.sleep(0.5)
    die(f"the task browser did not open its debugging port {PORT}")


def target():
    tid = state().get("target")
    pages = [t for t in http("/json/list") if t.get("type") == "page"]
    for t in pages:
        if t.get("id") == tid:
            return t
    if not pages:
        die("no open tab; run `browser.py open <url>` first")
    return pages[0]


class CDP:
    def __init__(self, ws_url):
        u = urllib.parse.urlparse(ws_url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\n"
                           f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n")
                          .encode())
        head = b""
        while b"\r\n\r\n" not in head:
            chunk = self.sock.recv(4096)
            if not chunk:
                die("DevTools websocket handshake failed")
            head += chunk
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            die("DevTools websocket handshake refused")
        self.buf = head.split(b"\r\n\r\n", 1)[1]
        self.next_id = 0
        self.events = []

    def _recv(self, n):
        while len(self.buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise ConnectionError("DevTools connection closed")
            self.buf += chunk
        data, self.buf = self.buf[:n], self.buf[n:]
        return data

    def _frame(self):
        message = b""
        while True:
            b1, b2 = self._recv(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._recv(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._recv(8))[0]
            payload = self._recv(n)
            if b1 & 0x0F == 8:
                raise ConnectionError("DevTools connection closed")
            if b1 & 0x0F in (9, 10):
                continue
            message += payload
            if b1 & 0x80:
                return json.loads(message.decode("utf-8"))

    def send(self, method, **params):
        self.next_id += 1
        data = json.dumps({"id": self.next_id, "method": method, "params": params}).encode()
        mask = os.urandom(4)
        n = len(data)
        head = bytes([0x81]) + (bytes([0x80 | n]) if n < 126 else
                                bytes([0xFE]) + struct.pack(">H", n) if n < 65536 else
                                bytes([0xFF]) + struct.pack(">Q", n))
        self.sock.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        while True:
            msg = self._frame()
            if msg.get("id") == self.next_id:
                if "error" in msg:
                    die(f"{method}: {msg['error'].get('message')}")
                return msg.get("result") or {}
            self.events.append(msg)

    def collect(self, seconds):
        end = time.time() + seconds
        self.sock.settimeout(0.5)
        while time.time() < end:
            try:
                self.events.append(self._frame())
            except socket.timeout:
                continue
        return self.events


def cmd_start():
    ensure()
    v = http("/json/version")
    kv("BROWSER", v.get("Browser"))
    kv("PORT", PORT)
    kv("DATA_DIR", posix(DATA))


def open_tab(url):
    ensure()
    t = http("/json/new?" + urllib.parse.quote(url, safe=""), method="PUT")
    st = state()
    st["target"] = t["id"]
    write(STATE, json.dumps(st))
    cdp = CDP(t["webSocketDebuggerUrl"])
    for _ in range(60):
        if cdp.send("Runtime.evaluate", expression="document.readyState", returnByValue=True)["result"].get("value") == "complete":
            break
        time.sleep(0.5)
    info = cdp.send("Runtime.evaluate", expression="JSON.stringify({u: location.href, t: document.title})",
                    returnByValue=True)["result"].get("value") or "{}"
    info = json.loads(info)
    kv("TARGET", t["id"])
    kv("URL", info.get("u"))
    kv("TITLE", info.get("t"))


def cmd_login(url=None):
    url = url or os.environ.get("TASK_BROWSER_LOGIN_URL")
    if not url:
        die("give the sign-in URL, or set TASK_BROWSER_LOGIN_URL")
    open_tab(url)
    print("LOGIN: sign in in the task browser window, then continue")


def cmd_shot(out, full=False):
    ensure()
    cdp = CDP(target()["webSocketDebuggerUrl"])
    params = {"format": "png"}
    if full:
        m = cdp.send("Page.getLayoutMetrics")
        size = m.get("cssContentSize") or m.get("contentSize")
        params.update(captureBeyondViewport=True,
                      clip={"x": 0, "y": 0, "width": size["width"], "height": size["height"], "scale": 1})
    data = base64.b64decode(cdp.send("Page.captureScreenshot", **params)["data"])
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_bytes(data)
    w, h = struct.unpack(">II", data[16:24])
    kv("PATH", posix(os.path.abspath(out)))
    kv("SIZE", f"{w}x{h}")
    kv("URL", target().get("url"))


def cmd_eval(expr):
    ensure()
    cdp = CDP(target()["webSocketDebuggerUrl"])
    r = cdp.send("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
    if r.get("exceptionDetails"):
        die("evaluation threw: " + json.dumps(r["exceptionDetails"].get("exception", {}).get("description")))
    print(json.dumps(r["result"].get("value"), indent=2, ensure_ascii=False))


def cmd_console(seconds, reload=False):
    ensure()
    cdp = CDP(target()["webSocketDebuggerUrl"])
    cdp.send("Runtime.enable")
    cdp.send("Log.enable")
    if reload:
        cdp.send("Page.reload", ignoreCache=True)
    n = 0
    for ev in cdp.collect(seconds):
        m, p = ev.get("method"), ev.get("params") or {}
        if m == "Runtime.consoleAPICalled":
            text = " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args") or [])
            print(f"CONSOLE {p.get('type')}: {text}")
        elif m == "Runtime.exceptionThrown":
            d = p.get("exceptionDetails") or {}
            print(f"EXCEPTION: {(d.get('exception') or {}).get('description') or d.get('text')}")
        elif m == "Log.entryAdded":
            e = p.get("entry") or {}
            print(f"LOG {e.get('level')}: {e.get('text')} {e.get('url') or ''}".rstrip())
        else:
            continue
        n += 1
    kv("MESSAGES", n)


def cmd_devtools():
    ensure()
    t = target()
    front = t.get("devtoolsFrontendUrl") or ""
    url = front if front.startswith("http") else BASE + front
    http("/json/new?" + urllib.parse.quote(url, safe=""), method="PUT")
    kv("DEVTOOLS", url)


def cmd_tabs():
    ensure()
    for t in http("/json/list"):
        if t.get("type") == "page":
            print(f"{t['id']}  {t.get('url')}  {t.get('title')}")


def cmd_close():
    ensure()
    http(f"/json/close/{target()['id']}")
    print("CLOSED")


def cmd_stop():
    if up():
        try:
            CDP(http("/json/version")["webSocketDebuggerUrl"]).send("Browser.close")
        except Exception:
            pass
    pid = state().get("pid")
    if pid:
        kill_pid(pid)
    STATE.unlink(missing_ok=True)
    print("STOPPED")


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    if cmd == "start" and not a:
        cmd_start()
    elif cmd == "login" and len(a) <= 1:
        cmd_login(*a)
    elif cmd == "open" and len(a) == 1:
        open_tab(a[0])
    elif cmd == "shot" and len(a) in (1, 2):
        cmd_shot(a[0], a[1:] == ["--full"])
    elif cmd == "eval" and len(a) == 1:
        cmd_eval(a[0])
    elif cmd == "console" and len(a) in (1, 2):
        cmd_console(float(a[0]), a[1:] == ["--reload"])
    elif cmd == "devtools" and not a:
        cmd_devtools()
    elif cmd == "tabs" and not a:
        cmd_tabs()
    elif cmd == "close" and not a:
        cmd_close()
    elif cmd == "stop" and not a:
        cmd_stop()
    else:
        usage(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

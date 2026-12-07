"""Once the current turn has ended, clear this agent session and submit <command> in the fresh one.

  relaunch.py <command>      the command as one argument
  relaunch.py -              read the command from stdin (keeps quotes and newlines verbatim)
  relaunch.py @<file>        read the command from a file

Modes, first that applies:
  pty        this session runs under ptyhost.py (TASK_PTY_STATE set): types into that host
  tmux       inside tmux (TMUX_PANE set): tmux send-keys to that pane
  keystroke  a desktop terminal on macOS (System Events, needs Accessibility permission), Windows (keyboard input
             to the foreground window), or Linux X11 (xdotool): pastes into the window focused now. If that window
             has lost focus when it fires, nothing is typed: the command is left on the clipboard instead.
  clipboard  anything else: copies the command; the user runs /clear and pastes it.
Env: TASK_CMD_DELAY seconds to wait before /clear (default 3); TASK_CMD_DRY=1 prints the plan and sends nothing;
     TASK_CMD_MODE forces a mode.
Output: MODE, TARGET, COMMAND, FIRES_IN.
"""
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import WINDOWS, die, kv, spawn_detached, usage

PTYHOST = str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts" / "ptyhost.py")
MAC = sys.platform == "darwin"


def sh(args, input=None):
    return subprocess.run(args, input=input, capture_output=True, text=True, encoding="utf-8", errors="replace")


def osa(script):
    return sh(["osascript", "-e", script]).stdout.strip()


def clip_set(text):
    if WINDOWS:
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        k.GlobalAlloc.restype = wintypes.HGLOBAL
        k.GlobalLock.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [wintypes.HGLOBAL]
        u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        data = text.encode("utf-16-le") + b"\0\0"
        for _ in range(10):
            if u.OpenClipboard(None):
                break
            time.sleep(0.1)
        else:
            return False
        try:
            u.EmptyClipboard()
            h = k.GlobalAlloc(0x0002, len(data))
            p = k.GlobalLock(h)
            ctypes.memmove(p, data, len(data))
            k.GlobalUnlock(h)
            return bool(u.SetClipboardData(13, h))
        finally:
            u.CloseClipboard()
    for tool in (["pbcopy"], ["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-ib"]):
        if shutil.which(tool[0]):
            return sh(tool, input=text).returncode == 0
    return False


def clip_get():
    if WINDOWS:
        return sh(["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"]).stdout
    for tool in (["pbpaste"], ["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-ob"]):
        if shutil.which(tool[0]):
            return sh(tool).stdout
    return ""


def notify(msg):
    if MAC:
        osa(f'display notification "{msg}" with title "task-cmd"')
    elif shutil.which("notify-send"):
        sh(["notify-send", "task-cmd", msg])


def foreground():
    if WINDOWS:
        import ctypes
        return str(ctypes.windll.user32.GetForegroundWindow())
    if MAC:
        return osa('tell application "System Events" to get name of first process whose frontmost is true')
    return sh(["xdotool", "getactivewindow"]).stdout.strip()


def keys_paste_enter():
    if WINDOWS:
        import ctypes
        u = ctypes.windll.user32
        for vk, up in ((0x11, 0), (0x56, 0), (0x56, 2), (0x11, 2)):
            u.keybd_event(vk, 0, up, 0)
            time.sleep(0.02)
        time.sleep(0.4)
        u.keybd_event(0x0D, 0, 0, 0)
        u.keybd_event(0x0D, 0, 2, 0)
    elif MAC:
        osa('tell application "System Events" to keystroke "v" using command down')
        time.sleep(0.4)
        osa('tell application "System Events" to key code 36')
    else:
        sh(["xdotool", "key", "--clearmodifiers", "ctrl+shift+v"])
        time.sleep(0.4)
        sh(["xdotool", "key", "Return"])


def fire_keystroke(target, delay, cmd):
    saved = clip_get()
    time.sleep(delay)
    for line in ("/clear", cmd):
        if foreground() != target:
            clip_set(cmd)
            notify("Focus moved away. Run /clear, then paste the command from the clipboard.")
            return
        clip_set(line)
        keys_paste_enter()
        time.sleep(2)
    clip_set(saved)


def fire_tmux(pane, delay, cmd):
    time.sleep(delay)
    for line in ("/clear", cmd):
        sh(["tmux", "send-keys", "-t", pane, "-l", line])
        time.sleep(0.4)
        sh(["tmux", "send-keys", "-t", pane, "Enter"])
        time.sleep(2)


def fire_pty(state, delay, cmd):
    time.sleep(delay)
    for line in ("/clear", cmd):
        sh([sys.executable, PTYHOST, "paste", state, line])
        time.sleep(0.4)
        sh([sys.executable, PTYHOST, "key", state, "Enter"])
        time.sleep(2)


def pick_mode():
    forced = os.environ.get("TASK_CMD_MODE")
    if forced:
        return forced
    if os.environ.get("TASK_PTY_STATE"):
        return "pty"
    if os.environ.get("TMUX_PANE"):
        return "tmux"
    if WINDOWS or (MAC and os.environ.get("TERM_PROGRAM")) or (
            os.environ.get("DISPLAY") and not os.environ.get("WAYLAND_DISPLAY") and shutil.which("xdotool")):
        return "keystroke"
    return "clipboard"


def main(argv):
    if argv[:1] == ["--fire"] and len(argv) == 5:
        mode, target, delay, cmd = argv[1], argv[2], float(argv[3]), Path(argv[4]).read_text(encoding="utf-8")
        Path(argv[4]).unlink(missing_ok=True)
        {"pty": fire_pty, "tmux": fire_tmux, "keystroke": fire_keystroke}[mode](target, delay, cmd)
        return
    if len(argv) != 1 or argv[0] in ("-h", "--help"):
        usage(__doc__, 0 if argv[:1] in (["-h"], ["--help"]) else 2)
    a = argv[0]
    cmd = sys.stdin.read() if a == "-" else Path(a[1:]).read_text(encoding="utf-8") if a.startswith("@") else a
    cmd = cmd.strip("\r\n")
    if not cmd:
        die("empty command")
    delay = float(os.environ.get("TASK_CMD_DELAY") or 3)
    mode = pick_mode()
    target = {"pty": os.environ.get("TASK_PTY_STATE"), "tmux": os.environ.get("TMUX_PANE"),
              "keystroke": foreground() if mode == "keystroke" else None}.get(mode) or "clipboard"
    kv("MODE", mode)
    kv("TARGET", target)
    kv("COMMAND", cmd)
    kv("FIRES_IN", delay)
    if os.environ.get("TASK_CMD_DRY") == "1":
        return
    if mode == "clipboard":
        if not clip_set(cmd):
            print("CLIPBOARD: unavailable; copy the command above by hand")
        return
    if mode not in ("pty", "tmux", "keystroke"):
        die(f"unknown mode {mode}")
    import tempfile
    fd, path = tempfile.mkstemp(prefix="task-cmd-", suffix=".txt")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(cmd)
    spawn_detached([sys.executable, os.path.abspath(__file__), "--fire", mode, target, str(delay), path])


if __name__ == "__main__":
    main(sys.argv[1:])

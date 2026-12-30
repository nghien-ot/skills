"""Evidence helpers. Media stays outside every repo.

  evidence.py dir      <task-slug> <unit>      create and print <workspace>/.task-evidence/<task-slug>/<unit>/{before,after}
                                                (the workspace is the folder holding the tracking repo)
  evidence.py manifest <evidence-dir>          Markdown manifest: role, file, bytes, dimensions, SHA-256; with no
                                                reference/before/after files, every file, role = its subfolder
  evidence.py pairs    <evidence-dir>          list scenario names missing a before or an after file
  evidence.py scan     <evidence-dir>          secret scan of every text file (logs, HAR, JSON) before it is shared

Name files <scenario>.<ext> in before/ and after/ so pairs line up by name.
"""
import hashlib
import os
import struct
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import current_branch, die, posix, record_created, usage, workspace_root

ROLES = ("reference", "before", "after")


def dims(path):
    try:
        with open(path, "rb") as f:
            head = f.read(64 * 1024)
    except OSError:
        return "-"
    if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
        w, h = struct.unpack(">II", head[16:24])
        return f"{w}x{h}"
    if head[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", head[6:10])
        return f"{w}x{h}"
    if head[:4] == b"RIFF" and head[8:12] == b"WEBP":
        kind = head[12:16]
        if kind == b"VP8X":
            w = int.from_bytes(head[24:27], "little") + 1
            h = int.from_bytes(head[27:30], "little") + 1
            return f"{w}x{h}"
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", head[26:30])
            return f"{w & 0x3fff}x{h & 0x3fff}"
        if kind == b"VP8L":
            b = head[21:25]
            w = 1 + (((b[1] & 0x3F) << 8) | b[0])
            h = 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
            return f"{w}x{h}"
    if head[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(head):
            if head[i] != 0xFF:
                i += 1
                continue
            marker = head[i + 1]
            size = struct.unpack(">H", head[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", head[i + 5:i + 9])
                return f"{w}x{h}"
            i += 2 + size
    return "-"


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def cmd_dir(args):
    if len(args) != 2:
        usage(__doc__)
    slug, unit = args
    wt = os.environ.get("TASK_WORKTREE")
    if wt:
        own = current_branch(wt)
        if own and own != slug:
            die(f"task slug is {own} (the task worktree's branch), not {slug}")
    d = Path(workspace_root(".")) / ".task-evidence" / slug / unit
    for r in ("before", "after"):
        (d / r).mkdir(parents=True, exist_ok=True)
    record_created(d)
    print(posix(d))


def files(role_dir):
    return sorted(p for p in Path(role_dir).rglob("*") if p.is_file() and not p.name.startswith("."))


def cmd_manifest(args):
    if len(args) != 1:
        usage(__doc__)
    print("| Role | File | Bytes | Dimensions | SHA-256 |")
    print("|------|------|-------|------------|---------|")
    root = Path(args[0])
    rows = [(role, f) for role in ROLES if (root / role).is_dir() for f in files(root / role)]
    if not rows and root.is_dir():
        for f in files(root):
            parts = f.relative_to(root).parts
            if f.name != "MANIFEST.md":
                rows.append((parts[0] if len(parts) > 1 else "-", f))
    for role, f in rows:
        print(f"| {role} | `{posix(f)}` | {f.stat().st_size} | {dims(f)} | `{sha256(f)}` |")


def cmd_pairs(args):
    if len(args) != 1:
        usage(__doc__)
    names = {}
    for role in ("before", "after"):
        rd = Path(args[0], role)
        names[role] = {f.stem for f in rd.iterdir() if f.is_file()} if rd.is_dir() else set()
    missing = 0
    for s in sorted(names["before"] | names["after"]):
        for role in ("before", "after"):
            if s not in names[role]:
                print(f"MISSING {role}: {s}")
                missing = 1
    if not missing:
        print("PAIRS: complete")
    return missing


def cmd_scan(args):
    if len(args) != 1:
        usage(__doc__)
    return subprocess.call([sys.executable, str(Path(__file__).with_name("secrets_scan.py")), "files", args[0]])


if __name__ == "__main__":
    cmds = {"dir": cmd_dir, "manifest": cmd_manifest, "pairs": cmd_pairs, "scan": cmd_scan}
    if len(sys.argv) < 2 or sys.argv[1] not in cmds:
        usage(__doc__)
    sys.exit(cmds[sys.argv[1]](sys.argv[2:]) or 0)

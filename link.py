"""Link every skill of this repo into the agent's global skills folder, so edits here go live in new sessions.

  link.py install [<skills-dir>]   link each skills/<name> to <skills-dir>/<name> (default ~/.claude/skills)
  link.py remove  [<skills-dir>]   remove only the links that point into this repo
  link.py status  [<skills-dir>]   show each skill's state
  link.py sync    [<skills-dir>]   install, then prune links to skills deleted from this repo (run it from a SessionStart hook)

Prints one `LINK: <name> <state>` line per skill (linked, ok, missing, conflict, removed, pruned) and `RESULT: ok|conflict`.
A name already taken by another folder or a link elsewhere is a conflict and is never overwritten.
On Windows it makes a symlink when allowed (Developer Mode or admin), else a directory junction, which needs neither.
"""
import os
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent / "skills"


def skills():
    return sorted(p for p in REPO.iterdir() if (p / "SKILL.md").is_file())


def state(src, dst):
    if not (dst.exists() or dst.is_symlink()):
        return "missing"
    if Path(os.path.realpath(dst)) == src.resolve():
        return "ok"
    return "conflict"


def make_link(src, dst):
    try:
        os.symlink(src, dst, target_is_directory=True)
        return
    except OSError:
        if os.name != "nt":
            raise
    subprocess.run(["cmd", "/c", "mklink", "/J", str(dst), str(src)], check=True, capture_output=True)


def unlink(dst):
    if os.name == "nt":
        os.rmdir(dst)
    else:
        dst.unlink()


def prune(dest):
    repo = REPO.resolve()
    for dst in sorted(dest.iterdir()):
        real = Path(os.path.realpath(dst))
        if real.parent == repo and not (real / "SKILL.md").is_file():
            unlink(dst)
            print(f"LINK: {dst.name} pruned")


def main(argv):
    if not argv or argv[0] not in ("install", "remove", "status", "sync") or len(argv) > 2:
        print(__doc__.strip())
        return 2
    cmd = argv[0]
    dest = Path(argv[1]).expanduser() if len(argv) == 2 else Path.home() / ".claude" / "skills"
    dest.mkdir(parents=True, exist_ok=True)
    conflict = False
    for src in skills():
        dst = dest / src.name
        s = state(src, dst)
        if cmd in ("install", "sync") and s == "missing":
            make_link(src, dst)
            s = "linked"
        elif cmd == "remove" and s == "ok":
            unlink(dst)
            s = "removed"
        conflict |= s == "conflict"
        print(f"LINK: {src.name} {s}")
    if cmd == "sync":
        prune(dest)
    print(f"DEST: {dest}")
    print(f"RESULT: {'conflict' if conflict else 'ok'}")
    return 1 if conflict else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

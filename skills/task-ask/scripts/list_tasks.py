"""List the tasks of the tracking repo without a model: one line per task, most recently updated first.

  list_tasks.py [<fragment>]   run from any checkout or worktree of the tracking repo. With a fragment, keep only
                               tasks whose slug or folder name contains it (literal, case-insensitive).

A live task's files sit on its own branch, so every worktree and the main checkout is scanned. A task's slug is the
`# <slug>` heading of its TASK.md; a slug found in several places keeps the copy from the worktree on branch <slug>,
else the main checkout's.
Output:
  COUNT: <n>
  TASK: <slug> | <phase>=<status> ... | <title> | <task-dir>     (one per task; title = first line of the statement)
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import die, git, posix, read, toplevel, usage

MAX_DEPTH = 4
SKIP = {".git", "node_modules"}
PHASE = re.compile(r"^\|\s*(discover|plan|implement)\s*\|\s*([^|]*?)\s*\|")


def worktrees():
    wt, branch = None, ""
    for line in git("worktree", "list", "--porcelain").splitlines() + [""]:
        if line.startswith("worktree "):
            wt = line[9:]
        elif line.startswith("branch "):
            branch = line[7:].replace("refs/heads/", "", 1)
        elif not line and wt:
            yield wt, branch
            wt, branch = None, ""


def task_files(root):
    root = Path(root)
    for dirpath, dirs, files in os.walk(root):
        depth = len(Path(dirpath).relative_to(root).parts)
        dirs[:] = [] if depth >= MAX_DEPTH - 1 else [d for d in dirs if d not in SKIP]
        if "TASK.md" in files:
            yield Path(dirpath) / "TASK.md"


def rows():
    for rank_main, (wt, branch) in enumerate(worktrees()):
        if not os.path.isdir(wt):
            continue
        for f in task_files(wt):
            text = read(f)
            lines = text.splitlines()
            slug = lines[0][2:].strip() if lines and lines[0].startswith("# ") else f.parent.name
            own = 0 if branch == slug else (1 if rank_main == 0 else 2)
            updated = git("-C", wt, "log", "-1", "--format=%ct", "--", str(f), check=False) or "0"
            phases = " ".join(f"{m.group(1)}={m.group(2).replace(' ', '')}" for m in map(PHASE.match, lines) if m)
            title, seen = "-", False
            for l in lines:
                if l.startswith("## Task"):
                    seen = True
                elif seen and l.strip():
                    title = l.strip()
                    break
            yield own, slug, int(updated), phases or "-", title, f.parent.name, posix(f.parent)


def main(argv):
    if len(argv) > 1 or argv[:1] in (["-h"], ["--help"]):
        usage(__doc__, 0 if argv[:1] in (["-h"], ["--help"]) else 2)
    if not toplevel("."):
        die("not inside a git repo")
    frag = (argv[0] if argv else "").lower()
    best = {}
    for r in sorted(rows(), key=lambda r: r[0]):
        best.setdefault(r[1], r)
    keep = [r for r in best.values() if not frag or frag in r[1].lower() or frag in r[5].lower()]
    keep.sort(key=lambda r: -r[2])
    print(f"COUNT: {len(keep)}")
    for _, slug, _, phases, title, _, d in keep:
        print(f"TASK: {slug} | {phases} | {title} | {d}")


if __name__ == "__main__":
    main(sys.argv[1:])

"""Land task-monitor edits on the skills repo's default branch, live for the next session that loads them.

  land.py check  <path>...              refuse paths someone else has uncommitted changes in; print CLEAN: true
  land.py swap   <target> <new-file>    replace a file atomically (a running reader keeps the old copy)
  land.py commit "<message>" <path>...  secret-scan, commit only these paths on the default branch under a lock,
                                        rebase on the remote, push

The skills repo is the git checkout holding this script, or TASK_SKILLS_REPO. Skills installed as plain copies
(not a checkout) cannot land: point TASK_SKILLS_REPO at a checkout. Monitors of parallel tasks share one lock
(<cache>/task-monitor/land.lock), so two never commit at once. Prints KEY: value lines.
"""
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import (cache_dir, commit_msg, current_branch, default_branch, die, dir_lock, git, git_ok, is_under,
                     kv, posix, real, remote_name, run, toplevel, usage)

SCAN = str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts" / "secrets_scan.py")


def repo():
    r = toplevel(os.environ.get("TASK_SKILLS_REPO") or Path(__file__).resolve().parents[3])
    if not r:
        die("the skills are not a git checkout here; set TASK_SKILLS_REPO to a checkout of the skills repo")
    return r


def rel(root, paths):
    out = []
    for p in paths:
        rp = real(p)
        if not os.path.exists(os.path.dirname(rp) or "."):
            die(f"no such path: {p}")
        if not is_under(rp, root) or rp.lower() == root.lower():
            die(f"outside the skills repo: {p}")
        out.append(rp[len(root.rstrip('/')) + 1:])
    return out


def on_default(root):
    base = default_branch(root) or "main"
    if current_branch(root) != base:
        die(f"the skills checkout is not on {base}")
    return base


def check(paths):
    root = repo()
    dirty = git("-C", root, "status", "--porcelain", "--", *rel(root, paths))
    if dirty:
        kv("CLEAN", "false")
        for l in dirty.splitlines():
            kv("DIRTY", l)
        sys.exit(1)
    on_default(root)
    kv("CLEAN", "true")


def swap(target, new):
    if not os.path.isfile(new):
        die(f"no such file: {new}")
    t = Path(target)
    tmp = t.with_name(f".{t.name}.monitor.{os.getpid()}")
    try:
        shutil.copyfile(new, tmp)
        if t.exists():
            shutil.copymode(t, tmp)
        for i in range(20):
            try:
                os.replace(tmp, t)
                break
            except PermissionError:
                if i == 19:
                    raise
                time.sleep(0.25)
    except OSError as e:
        tmp.unlink(missing_ok=True)
        die(f"swap failed: {e}")
    kv("SWAPPED", posix(t))


def commit(msg, paths):
    root = repo()
    rels = rel(root, paths)
    rem = remote_name()
    with dir_lock(Path(os.environ.get("TASK_MONITOR_HOME") or cache_dir("task-monitor")) / "land.lock",
                  tries=60, delay=2):
        base = on_default(root)
        git("-C", root, "add", "--", *rels)
        if git_ok("-C", root, "diff", "--cached", "--quiet", "--", *rels):
            kv("COMMITTED", "none")
            return
        r = run([sys.executable, SCAN, "staged", root], check=False)
        if r.returncode:
            sys.stdout.write(r.stdout)
            git("-C", root, "reset", "--quiet", "--", *rels)
            die("secret scan failed: nothing was committed")
        git("-C", root, "commit", "-q", "-m", commit_msg(f"task-monitor: {msg}"), "--", *rels)
        if not git_ok("-C", root, "push", "-q", rem, base):
            if not git_ok("-C", root, "pull", "-q", "--rebase", "--autostash", rem, base):
                die(f"rebase on {rem}/{base} failed; resolve by hand")
            if not git_ok("-C", root, "push", "-q", rem, base):
                die("push failed")
        kv("COMMITTED", git("-C", root, "rev-parse", "--short", "HEAD"))
        kv("PATHS", " ".join(rels))


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    if cmd == "check" and a:
        check(a)
    elif cmd == "swap" and len(a) == 2:
        swap(*a)
    elif cmd == "commit" and len(a) >= 2:
        commit(a[0], a[1:])
    else:
        usage(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

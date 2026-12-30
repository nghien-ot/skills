"""The round-start rebase contract (REBASE.md) as commands, for one code worktree. Plain git: works on any provider.

  rebase.py start   <worktree> <target-branch> [--merge]
                                                    verify, fetch, rebase; prints PRE/TARGET and one of
                                                    REBASE_PRODUCED_NO_CHANGE, REBASED: <new-sha>,
                                                    CONFLICT <paths> (rebase left paused).
                                                    --merge merges the target in instead of rebasing: MERGED: <new-sha>
  rebase.py publish <worktree> <pre-sha>            after a clean rebase or merge: push and readback. A normal push
                                                    when <pre-sha> is an ancestor of HEAD, else an exact lease
  rebase.py compare <worktree> <old-base> <old-sha> <new-base>
                                                    UNIT_COMMITS unchanged|changed (range-diff) and
                                                    TARGET_TOUCHED yes|no (target moved in files the unit touches)

Exit codes: 0 ok, 3 CONFLICT, 4 UNEXPECTED_REMOTE_HISTORY, 5 REBASE_PUBLICATION_UNVERIFIED, 2 usage, 1 other.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import current_branch, git, git_ok, kv, remote_name, run, usage


def fail(code, msg):
    print(msg, file=sys.stderr)
    sys.exit(code)


def start(wt, target, merge=False):
    rem, branch = remote_name(), current_branch(wt)
    if not branch:
        fail(4, "UNEXPECTED_REMOTE_HISTORY: detached HEAD")
    if git("-C", wt, "status", "--porcelain"):
        fail(4, "UNEXPECTED_REMOTE_HISTORY: working tree not clean")
    if not git_ok("-C", wt, "fetch", "--quiet", rem, branch, target):
        fail(1, "fetch failed")
    pre = git("-C", wt, "rev-parse", "HEAD")
    if pre != git("-C", wt, "rev-parse", f"{rem}/{branch}"):
        fail(4, f"UNEXPECTED_REMOTE_HISTORY: local {pre} != {rem}/{branch}")
    kv("PRE", pre)
    kv("TARGET", f"{target} {git('-C', wt, 'rev-parse', f'{rem}/{target}')}")
    step = "merge" if merge else "rebase"
    args = (["merge", "--quiet", "--no-edit", "-m", f"[ai-assisted] Merge {target} into {branch}"] if merge
            else ["rebase", "--quiet"])
    if not git_ok("-C", wt, *args, f"{rem}/{target}"):
        paths = git("-C", wt, "diff", "--name-only", "--diff-filter=U", check=False).split()
        if not paths:
            fail(1, f"git {step} failed without a conflict; run it in the worktree to see why")
        kv("CONFLICT", " ".join(paths))
        print(f"Resolve only unambiguous conflicts, then: git add <paths> && "
              f"{'git commit --no-edit' if merge else 'git rebase --continue'}; or git {step} --abort")
        sys.exit(3)
    new = git("-C", wt, "rev-parse", "HEAD")
    print("REBASE_PRODUCED_NO_CHANGE" if new == pre else f"{'MERGED' if merge else 'REBASED'}: {new}")


def publish(wt, pre):
    rem, branch = remote_name(), current_branch(wt)
    gd = Path(git("-C", wt, "rev-parse", "--absolute-git-dir"))
    if (gd / "rebase-merge").is_dir() or (gd / "rebase-apply").is_dir():
        fail(1, "rebase still in progress")
    if (gd / "MERGE_HEAD").exists():
        fail(1, "merge still in progress")
    if git("-C", wt, "status", "--porcelain"):
        fail(1, "working tree not clean")
    head = git("-C", wt, "rev-parse", "HEAD")
    if head == pre:
        print("REBASE_PRODUCED_NO_CHANGE: nothing to publish")
        return
    git("-C", wt, "fetch", "--quiet", rem, branch)
    if git("-C", wt, "rev-parse", f"{rem}/{branch}") != pre:
        fail(4, f"UNEXPECTED_REMOTE_HISTORY: remote moved from {pre}")
    forward = git_ok("-C", wt, "merge-base", "--is-ancestor", pre, "HEAD")
    lease = [] if forward else [f"--force-with-lease=refs/heads/{branch}:{pre}"]
    if not git_ok("-C", wt, "push", "--quiet", *lease, rem, f"HEAD:refs/heads/{branch}"):
        fail(5, f"REBASE_PUBLICATION_UNVERIFIED: {'push' if forward else 'lease push'} rejected")
    git("-C", wt, "fetch", "--quiet", rem, branch)
    if git("-C", wt, "rev-parse", f"{rem}/{branch}") != head:
        fail(5, f"REBASE_PUBLICATION_UNVERIFIED: remote != {head}")
    kv("PUBLISHED", f"{branch} {pre} -> {head}")


def compare(wt, old_base, old_sha, new_base):
    r = run(["git", "-C", wt, "range-diff", "--no-color", f"{old_base}..{old_sha}", f"{new_base}..HEAD"], check=False)
    rd = (r.stdout + r.stderr).strip()
    if r.returncode:
        kv("UNIT_COMMITS", f"unknown (range-diff failed: {rd.splitlines()[0] if rd else '?'})")
    elif not rd or any(not re.match(r"^[0-9-]+: +[0-9a-f-]+ = ", l) for l in rd.splitlines()):
        kv("UNIT_COMMITS", "changed")
        print(rd)
    else:
        kv("UNIT_COMMITS", "unchanged")
    mine = set(git("-C", wt, "diff", "--name-only", new_base, "HEAD").split("\n"))
    moved = set(git("-C", wt, "diff", "--name-only", old_base, new_base).split("\n"))
    touched = sorted((mine & moved) - {""})
    kv("TARGET_TOUCHED", "yes" if touched else "no")
    for t in touched:
        print(f"  {t}")


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    if a and not os.path.isdir(a[0]):
        fail(1, f"no such worktree {a[0]}")
    if cmd == "start" and len(a) == 2:
        start(*a)
    elif cmd == "start" and len(a) == 3 and a[2] == "--merge":
        start(a[0], a[1], merge=True)
    elif cmd == "publish" and len(a) == 2:
        publish(*a)
    elif cmd == "compare" and len(a) == 4:
        compare(*a)
    else:
        usage(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

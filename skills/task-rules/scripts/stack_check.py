"""Will a stacked MR still merge cleanly once its base MR is squash-merged? Moves no ref; never fetches or pushes.

  stack_check.py <code-worktree> <base-branch> <default-branch> [<child-ref>=HEAD]

The base and child are used as given when they resolve, else as <remote>/<ref>. The default branch is read
from the remote first, since the platform merges into that one and a local copy may be old. Fetch first
if the remote may have moved.

BASE_TIP is the base commit the child sits on (merge-base of base and child). Two checks:

  OVERLAP      each region the child's own commits (BASE_TIP..child) change that the base's own commits
               (merge-base(default, BASE_TIP)..BASE_TIP) added or changed, including adjacent lines, which
               git also merges as one conflicting hunk. A file the base creates and the child edits is
               the common case.
  SQUASH_SIM   squash the base onto the default branch as one commit (in memory), then merge the child
               against it with `git merge-tree`, the same merge the platform does after the base lands.

Prints BASE_TIP, MERGE_BASE, OVERLAP lines, SQUASH_SIM: clean | conflict <paths> | base-conflicts <paths>,
and VERDICT: ok | split-overlap. Exit 0 ok, 3 split-overlap, 2 usage, 1 other.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tasklib import kv, remote_name, run, usage

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def git(cwd, *args, check=True):
    done = run(["git", "-C", cwd, *args], check=False)
    if check and done.returncode:
        sys.exit(f"ERROR: git {' '.join(args)}: {done.stderr.strip()}")
    return done


def resolve(cwd, ref, remote_first=False):
    remote = f"{remote_name()}/{ref}"
    candidates = (ref, remote)
    for candidate in reversed(candidates) if remote_first else candidates:
        done = git(cwd, "rev-parse", "--verify", "--quiet", f"{candidate}^{{commit}}", check=False)
        if done.returncode == 0:
            return done.stdout.strip()
    sys.exit(f"ERROR: cannot resolve {ref} or {remote}")


def span(start, count):
    start, count = int(start), 1 if count is None else int(count)
    return (start, start + count - 1) if count else (start, start + 1)


def hunks(cwd, old, new, side):
    out = git(cwd, "diff", "-U0", "--no-color", "--no-ext-diff", "--no-renames", old, new).stdout
    regions, path = {}, None
    for line in out.splitlines():
        if line.startswith("diff --git "):
            path = None
        elif line.startswith("--- a/") and side == "old":
            path = line[6:]
        elif line.startswith("+++ b/") and side == "new":
            path = line[6:]
        elif line.startswith("+++ /dev/null") or line.startswith("--- /dev/null"):
            continue
        else:
            match = HUNK.match(line)
            if match and path:
                a, b, c, d = match.groups()
                regions.setdefault(path, []).append(span(a, b) if side == "old" else span(c, d))
    return regions


def overlaps(child, base):
    found = []
    for path, child_spans in child.items():
        for cs, ce in child_spans:
            for bs, be in base.get(path, []):
                if cs <= be + 1 and bs <= ce + 1:
                    found.append((path, cs, ce, bs, be))
    return found


def conflict_paths(text):
    names = []
    for line in text.splitlines()[1:]:
        if not line.strip():
            break
        names.append(line.strip())
    return sorted(set(names))


def squash_sim(cwd, default, base_tip, child):
    onto = git(cwd, "merge-tree", "--write-tree", "--name-only", default, base_tip, check=False)
    if onto.returncode:
        return "base-conflicts " + " ".join(conflict_paths(onto.stdout) or ["?"])
    tree = onto.stdout.splitlines()[0]
    squash = git(cwd, "commit-tree", tree, "-p", default, "-m", "stack_check squash").stdout.strip()
    merged = git(cwd, "merge-tree", "--write-tree", "--name-only", squash, child, check=False)
    if merged.returncode == 0:
        return "clean"
    if merged.returncode == 1:
        return "conflict " + " ".join(conflict_paths(merged.stdout) or ["?"])
    sys.exit(f"ERROR: merge-tree failed: {merged.stderr.strip()}")


def main(argv):
    if len(argv) not in (3, 4):
        usage(__doc__)
    cwd, base_ref, default_ref = argv[:3]
    if not os.path.isdir(cwd):
        sys.exit(f"ERROR: no such worktree {cwd}")
    child = resolve(cwd, argv[3] if len(argv) == 4 else "HEAD")
    base = resolve(cwd, base_ref)
    default = resolve(cwd, default_ref, remote_first=True)
    base_tip = git(cwd, "merge-base", base, child).stdout.strip()
    merge_base = git(cwd, "merge-base", default, base_tip).stdout.strip()
    kv("BASE_TIP", base_tip)
    kv("MERGE_BASE", merge_base)
    if base_tip != base:
        print(f"NOTE: child does not contain {base_ref} tip {base[:12]}; checked against {base_tip[:12]}")
    found = overlaps(hunks(cwd, base_tip, child, "old"), hunks(cwd, merge_base, base_tip, "new"))
    for path, cs, ce, bs, be in found:
        print(f"OVERLAP: {path} child changes base-tip lines {cs}-{ce}; base MR added or changed {bs}-{be}")
    if not found:
        print("OVERLAP: none")
    sim = squash_sim(cwd, default, base_tip, child)
    kv("SQUASH_SIM", sim)
    ok = not found and sim == "clean"
    kv("VERDICT", "ok" if ok else "split-overlap")
    if not ok:
        print("Fix the split: move each overlapping change into the base MR, or the whole file into one MR.")
    return 0 if ok else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

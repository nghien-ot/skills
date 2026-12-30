"""Merge request mechanics for one code worktree, on whichever provider its remote lives (see provider.py).

  mr.py ready  <worktree> <tested-sha>       clean tree, not the default branch, git diff --check, HEAD == tested SHA
  mr.py push   <worktree>                    secret scan of what the push publishes, normal push (never force),
                                             then remote SHA == HEAD
  mr.py find   <worktree>                    open MR for the branch: IID, URL, AUTHOR, HEAD (or NONE)
  mr.py upload <worktree> <file>...          attach files for the description (scanned first); prints "<file> -> <markdown>"
  mr.py lint   <description-file>            secret scan + leak grep + history grep; exit 1 with the hits
  mr.py create <worktree> <title> <description-file> [--target <branch>] [--squash] [--remove-source] [--draft]
                                             create against <branch> (default: the default branch; a stacked spec
                                             passes its dependency's code branch), then `show` + exact check
  mr.py undraft <worktree> <iid>             mark a draft MR ready for review, then read DRAFT back
  mr.py put    <worktree> <iid> <description-file> [<stale-strings-file>]
                                             replace the description, then exact check + each stale line absent
  mr.py show   <worktree> <iid>              readback: URL, author, ME and MINE, state, branches, MR head vs local vs remote, conflicts

Exit 6 with `MANUAL: ...` when the remote's provider has no adapter: do that step in the web UI.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import current_branch, default_branch, die, git, kv, read, remote_name, run, usage
from provider import Manual, detect, manual_exit

LEAK = re.compile(r"\b[DPRTMB][0-9]+(-[0-9]+)?\b|PLAN\.md|SPEC\.md|TASK\.md|TEST-PLAN|BIG_PICTURE|handoff|"
                  r"/Users/|/home/|[A-Za-z]:[\\/]Users[\\/]|~/|\.task-evidence|worktree")
HISTORY = re.compile(r"previously|fixed in|update:|round [0-9]|superseded|earlier|no longer|now also", re.I)
SCAN = str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts" / "secrets_scan.py")


def norm(text):
    return (text or "").replace("\r\n", "\n").rstrip("\n")


def same_description(persisted, path):
    if norm(persisted) == norm(read(path)):
        print("DESCRIPTION: exact match")
        return True
    print("DESCRIPTION: MISMATCH")
    return False


def ready(wt, tested):
    branch, base = current_branch(wt), default_branch(wt)
    if not branch or branch == base:
        die("on the default branch or detached")
    if git("-C", wt, "status", "--porcelain"):
        die("working tree not clean")
    if run(["git", "-C", wt, "diff", "--check", f"{remote_name()}/{base}...HEAD"], check=False).returncode:
        die("git diff --check failed")
    head = git("-C", wt, "rev-parse", "HEAD")
    if head != git("-C", wt, "rev-parse", tested):
        die(f"HEAD {head[:12]} is not the tested SHA {tested}")
    kv("READY", f"{branch} at {head} (target {base})")


def push(wt):
    rem, branch, base = remote_name(), current_branch(wt), default_branch(wt)
    if not branch:
        die("detached HEAD")
    since = f"{rem}/{branch}" if git("-C", wt, "rev-parse", "--verify", "--quiet", f"{rem}/{branch}",
                                     check=False) else f"{rem}/{base}"
    r = run([sys.executable, SCAN, "range", wt, f"{since}..HEAD"], check=False)
    sys.stdout.write(r.stdout)
    if r.returncode:
        die("secret scan failed: nothing was pushed")
    git("-C", wt, "push", "--quiet", "-u", rem, f"HEAD:refs/heads/{branch}")
    git("-C", wt, "fetch", "--quiet", rem, branch)
    head = git("-C", wt, "rev-parse", "HEAD")
    if git("-C", wt, "rev-parse", f"{rem}/{branch}") != head:
        die("remote SHA differs from HEAD after push")
    kv("PUSHED", f"{branch} {head}")


def lint(path):
    hits = 0
    r = run([sys.executable, SCAN, "files", path], check=False)
    if r.returncode:
        sys.stdout.write(r.stdout)
        hits = 1
    lines = read(path).splitlines()
    leak = [f"{i}:{l}" for i, l in enumerate(lines, 1) if LEAK.search(l)]
    hist = [f"{i}:{l}" for i, l in enumerate(lines, 1) if HISTORY.search(l)]
    if leak:
        print("\n".join(leak))
        print("LEAK: rewrite the lines above for an outside reviewer")
        hits = 1
    if hist:
        print("\n".join(hist))
        print("HISTORY: rewrite the lines above as current state")
        hits = 1
    if not hits:
        print("LINT: clean")
    sys.exit(hits)


def show(wt, iid, p=None):
    p = p or detect(wt)
    rem, branch = remote_name(), current_branch(wt)
    git("-C", wt, "fetch", "--quiet", rem, branch, check=False)
    local = git("-C", wt, "rev-parse", "HEAD")
    remote = git("-C", wt, "rev-parse", "--verify", "--quiet", f"{rem}/{branch}", check=False) or "none"
    m = p.get(iid)
    kv("URL", m["url"])
    kv("IID", m["iid"])
    kv("AUTHOR", m["author"])
    me = p.me()
    kv("ME", me)
    kv("MINE", m["author"] == me)
    kv("STATE", m["state"])
    kv("DRAFT", m["draft"])
    kv("BRANCHES", f"{m['source']} -> {m['target']}")
    kv("HEAD", f"mr={m['head']} local={local} remote={remote}")
    kv("ALIGNED", m["head"] == local == remote)
    kv("CONFLICTS", f"{m['conflicts']} ({m['merge_status']})")
    kv("PIPELINE", f"{m['pipeline']} {m['pipeline_url']}".rstrip())
    kv("OPTIONS", m["options"])
    return m


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, a = argv[0], argv[1:]
    try:
        if cmd == "ready" and len(a) == 2:
            ready(*a)
        elif cmd == "push" and len(a) == 1:
            push(a[0])
        elif cmd == "lint" and len(a) == 1:
            lint(a[0])
        elif cmd == "find" and len(a) == 1:
            found = detect(a[0]).find(current_branch(a[0]))
            if not found:
                print("NONE")
            for m in found:
                kv("IID", m["iid"])
                kv("URL", m["url"])
                kv("AUTHOR", m["author"])
                kv("HEAD", m["head"])
        elif cmd == "upload" and len(a) >= 2:
            for f in a[1:]:
                if not os.path.isfile(f):
                    die(f"no such file {f}")
            for f, md in detect(a[0]).upload(a[1:]):
                print(f"{f} -> {md}")
        elif cmd == "create" and len(a) >= 3:
            wt, title, desc, rest = a[0], a[1], a[2], a[3:]
            target, squash, remove, draft = default_branch(wt), False, False, False
            while rest:
                if rest[0] == "--target" and len(rest) > 1:
                    target, rest = rest[1], rest[2:]
                elif rest[0] == "--squash":
                    squash, rest = True, rest[1:]
                elif rest[0] == "--remove-source":
                    remove, rest = True, rest[1:]
                elif rest[0] == "--draft":
                    draft, rest = True, rest[1:]
                else:
                    usage(__doc__)
            p = detect(wt)
            iid = p.create(current_branch(wt), target, title, read(desc), squash, remove, draft)
            if not iid:
                die("AMBIGUOUS_MUTATION: create returned no IID")
            m = show(wt, iid, p)
            sys.exit(0 if same_description(m["description"], desc) else 1)
        elif cmd == "undraft" and len(a) == 2:
            p = detect(a[0])
            p.undraft(a[1])
            still = bool(p.get(a[1])["draft"])
            kv("DRAFT", str(still).lower())
            sys.exit(1 if still else 0)
        elif cmd == "put" and len(a) in (3, 4):
            wt, iid, desc = a[:3]
            p = detect(wt)
            p.set_description(iid, read(desc))
            persisted = p.get(iid)["description"]
            ok = same_description(persisted, desc)
            if len(a) == 4:
                for stale in read(a[3]).splitlines():
                    if stale and stale in persisted:
                        die(f"stale text still present: {stale}")
                print("STALE: all absent")
            sys.exit(0 if ok else 1)
        elif cmd == "show" and len(a) == 2:
            show(*a)
        else:
            usage(__doc__)
    except Manual as e:
        manual_exit(e)


if __name__ == "__main__":
    main(sys.argv[1:])

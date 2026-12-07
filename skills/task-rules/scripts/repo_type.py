"""Repo types for the task pipeline. One JSON file at the tracking repo's root records, per repo, what the
repo is and which dev-shell persona its sessions run under.

  repo_type.py get     <path>   resolve <path> to its repo, and inside a monorepo to its app path. Prints
                                REPO/MONO/PATH/TYPE/DESC/PERSONA; an unrecorded repo prints TYPE: unknown and
                                PERSONA as the fallback, so a caller always gets a persona
  repo_type.py persona <path>   just that PERSONA
  repo_type.py set     <repo>   read one repo entry as JSON on stdin, merge it into the file, commit and push it
  repo_type.py show             print the file

The file is <tracking-repo-root>/repo-types.json. The tracking repo is $TASK_TRACKING_REPO when set, else the
main checkout of the repo holding the current directory. An entry is:

  {"isMonoRepo": false, "type": "frontend", "desc": "one line"}
  {"isMonoRepo": true,  "type": "backend",  "desc": "one line",
   "paths": {"services/api": {"type": "backend", "desc": "one line"}}}

`set` commits to the default branch: the one sanctioned exception to task_git.py's rule that only `finish`
writes it. It refuses a dirty or off-default main checkout, locks against concurrent writers, and rolls back
on a failed push.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import (commit_msg, current_branch, default_branch, die, dir_lock, fallback_persona, git, kv,
                     main_checkout, no_push, posix, real, remote_name, run, toplevel, usage)


def tracking_root():
    return os.environ.get("TASK_TRACKING_REPO") or main_checkout(".")


def types_file():
    return Path(tracking_root(), "repo-types.json")


def load():
    f = types_file()
    if not f.is_file():
        return None
    return json.loads(f.read_text(encoding="utf-8"))


def subpath(path):
    top = toplevel(path)
    if not top:
        return None
    rel = os.path.relpath(real(path), top)
    return "" if rel == "." else Path(rel).as_posix()


def get(path, quiet=False):
    if not toplevel(path):
        die(f"not a git worktree: {path}")
    repo = Path(main_checkout(path)).name
    data = load() or {}
    info = {"REPO": repo}
    if repo not in data:
        if not quiet:
            print(f"repo-type: no recorded type for {repo}; using {fallback_persona()} "
                  "(record it with the repo-type skill)", file=sys.stderr)
        info.update(TYPE="unknown", PERSONA=fallback_persona())
        return info
    entry, sub = data[repo], subpath(path) or ""
    keys = [k for k in (entry.get("paths") or {}) if sub == k or sub.startswith(k + "/")]
    k = max(keys, key=len) if keys else ""
    node = entry["paths"][k] if k else entry
    info.update(MONO=str(bool(entry.get("isMonoRepo"))).lower(), PATH=k or "-", TYPE=node["type"],
                DESC=node["desc"], PERSONA=node["type"])
    return info


def valid(e):
    def s(x):
        return isinstance(x, str) and x
    if not (isinstance(e, dict) and isinstance(e.get("isMonoRepo"), bool) and s(e.get("type")) and s(e.get("desc"))):
        return False
    if e["isMonoRepo"]:
        p = e.get("paths")
        return isinstance(p, dict) and p and all(s(v.get("type")) and s(v.get("desc")) for v in p.values())
    return True


def set_entry(repo):
    root = tracking_root()
    dflt = default_branch(root)
    if not dflt:
        die(f"cannot resolve the default branch of {root}")
    if current_branch(root) != dflt:
        die(f"the tracking repo is on {current_branch(root)}, not {dflt}; repo types are committed to {dflt}")
    if git("-C", root, "status", "--porcelain", "--untracked-files=no"):
        die("the tracking repo has uncommitted changes; refusing to commit a repo type over them")
    try:
        entry = json.loads(sys.stdin.read())
    except ValueError:
        entry = None
    if not valid(entry):
        die(f"invalid entry for {repo}: needs isMonoRepo (bool), type, desc, and paths when isMonoRepo")
    lock = Path(git("-C", root, "rev-parse", "--path-format=absolute", "--git-dir")) / "repo-types.lock"
    with dir_lock(lock, tries=120):
        pre = git("-C", root, "rev-parse", "HEAD")
        data = load() or {}
        data[repo] = entry
        f = types_file()
        f.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        git("-C", root, "add", "--", str(f))
        if run(["git", "-C", root, "commit", "--quiet", "-m", commit_msg(f"repo-types: record {repo}")],
               check=False).returncode:
            git("-C", root, "reset", "--hard", "--quiet", pre)
            die("commit failed; rolled back")
        if no_push():
            kv("PUSH-SKIPPED", dflt)
        elif run(["git", "-C", root, "push", "--quiet", remote_name(), f"HEAD:refs/heads/{dflt}"],
                 check=False).returncode:
            git("-C", root, "reset", "--hard", "--quiet", pre)
            die(f"push of {dflt} rejected; rolled back")
    kv("SET", repo)
    kv("FILE", posix(types_file()))
    kv("HEAD", git("-C", root, "rev-parse", "--short", "HEAD"))


def main(argv):
    if not argv:
        usage(__doc__)
    cmd, args = argv[0], argv[1:]
    if cmd == "get" and len(args) == 1:
        for k, v in get(args[0]).items():
            kv(k, v)
    elif cmd == "persona" and len(args) == 1:
        print(get(args[0], quiet=True)["PERSONA"])
    elif cmd == "set" and len(args) == 1:
        set_entry(args[0])
    elif cmd == "show" and not args:
        f = types_file()
        if not f.is_file():
            kv("TYPE-FILE", f"missing ({posix(f)})")
        else:
            kv("TYPE-FILE", posix(f))
            print(json.dumps(load(), indent=2))
    else:
        usage(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])

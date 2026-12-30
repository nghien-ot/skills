"""Git plumbing for the task pipeline. One task = one branch <task-slug> in one worktree ../<repo>-<task-slug>.
Every commit is pushed to its task branch; a default branch is only ever written by `finish`.

  task_git.py init        <task-dir> <task-slug>        from the tracking repo's main checkout: worktree ../<repo>-<slug>
                                                         on a new branch <slug> from <remote>/<default>; TASK.md skeleton
                                                         (statement on stdin); .sessions/ and .tmp/ excluded; commit; push.
                                                         Prints WORKTREE/BRANCH
  task_git.py attach      <task-slug>                   print the task worktree, re-creating it from the task branch when missing
  task_git.py unit-base   <task-worktree> <unit>        tag <task-branch>/<unit>-base at HEAD unless it exists (local only).
                                                         Prints TAG/BASE
  task_git.py commit      <task-worktree> <message> <path>...
                                                         stage only <path>s (relative to the task worktree), commit if anything
                                                         changed, push. Serialised by a lock. Prints WARN: TASK.md when a
                                                         committed TASK.md passes TASK_MD_BUDGET bytes (default 6144)
  task_git.py push        [<dir>]                       push the current task branch of <dir> (default .) and verify the remote
  task_git.py clone       <repo-url-or-name>            the one shared read clone ../<repo-name>: clone if missing, else fetch.
                                                         Prints PATH/HEAD/DEFAULT
  task_git.py code-open   <repo> <task-slug> <PNN-slug> [<from-ref>]
                                                         clone ../<repo-name> if missing, fetch, worktree
                                                         ../<repo-name>-<task-slug>-<PNN> on <task-slug>/<PNN-slug> from
                                                         <from-ref> (default <remote>/<default>), pushed. Prints WORKTREE/BRANCH/BASE
  task_git.py code-before <code-worktree> <base-sha>    detached worktree .tmp/worktrees/<code-worktree name>-before at <base-sha>
  task_git.py explore     <repo-dir> <ref> <name>       detached worktree .tmp/worktrees/<name> at <ref>. Prints WORKTREE/AT
  task_git.py drop        <path>                        force-remove a .tmp/worktrees/ worktree (and its registration)
  task_git.py code-close  <code-worktree>               remove a spec's code worktree once its MR merged (only when clean)
  task_git.py cleanup     <task-slug> [--finished]      empty the task worktree's .tmp/; with --finished also its code
                                                         worktrees, task worktree, and evidence folder (each only when clean
                                                         and pushed). Prints UNTRACKED and STRAY lines
  task_git.py finish      <task-slug>                   from the main checkout, once every code MR is merged: merge <slug> into
                                                         the default branch (--no-ff), push it, then cleanup --finished

.tmp/ is the excluded temp root at the top of the task worktree ($TASK_WORKTREE), or of the current repo when no
task worktree is set: .tmp/worktrees/ for temp worktrees, .tmp/scratch/ for output and dumps.

Env: TASK_COMMIT_PREFIX (default [ai-assisted]), TASK_NO_PUSH=1 skips pushes (offline only),
     TASK_REMOTE (default origin), TASK_MD_BUDGET (default 6144). Pushes are never forced.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tasklib import (current_branch, default_branch, die, git, git_ok, kv, main_checkout, no_push, posix, real,
                     record_created, remote_name, rmtree, run, same_path, toplevel, usage, workspace_root, write,
                     commit_msg, dir_lock, common_dir)

TASK_SKELETON = """# {slug}

## Task

{statement}

## Phases

| Phase | Status |
|-------|--------|
| discover | running |
| plan | pending |
| implement | pending |

## Decisions

## Feedback
"""


def bad():
    usage(__doc__)


def exclude(repo_dir, pattern):
    ex = Path(common_dir(repo_dir)) / "info" / "exclude"
    ex.parent.mkdir(parents=True, exist_ok=True)
    lines = ex.read_text(encoding="utf-8").splitlines() if ex.exists() else []
    if pattern not in lines:
        with open(ex, "a", encoding="utf-8") as f:
            f.write(("" if not lines or ex.read_text(encoding="utf-8").endswith("\n") else "\n") + pattern + "\n")


def tmp_root(d="."):
    base = os.environ.get("TASK_WORKTREE") or toplevel(d)
    if not base:
        die(f"not inside a git worktree: {d}")
    base = real(base)
    exclude(base, ".tmp/")
    for sub in ("worktrees", "scratch"):
        Path(base, ".tmp", sub).mkdir(parents=True, exist_ok=True)
    return posix(Path(base, ".tmp"))


def task_wt(slug, path="."):
    mc = Path(main_checkout(path))
    return posix(Path(workspace_root(path)) / f"{mc.name}-{slug}")


def push_branch(d="."):
    d = str(d)
    branch = current_branch(d)
    if not branch:
        die(f"detached HEAD in {d}; nothing to push")
    if branch == default_branch(d):
        die(f"refusing to push the default branch {branch}; task work goes on task branches")
    if no_push():
        kv("PUSH-SKIPPED", branch)
        return
    rem = remote_name()
    r = run(["git", "-C", d, "push", "--quiet", "-u", rem, f"HEAD:refs/heads/{branch}"], check=False)
    if r.returncode:
        sys.stderr.write(r.stderr)
        die(f"push of {branch} rejected (remote moved?)")
    git("-C", d, "fetch", "--quiet", rem, branch)
    if git("-C", d, "rev-parse", f"{rem}/{branch}") != git("-C", d, "rev-parse", "HEAD"):
        die(f"remote {branch} != HEAD after push")
    kv("PUSHED", f"{branch} {git('-C', d, 'rev-parse', '--short', 'HEAD')}")


def quiet_push(d):
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        push_branch(d)


def init(args):
    if len(args) != 2:
        bad()
    taskdir, slug = args
    statement = sys.stdin.read().strip()
    if not statement:
        die("task statement expected on stdin")
    mc = main_checkout(".")
    os.chdir(mc)
    rem = remote_name()
    dflt = default_branch(".")
    if not dflt:
        die("cannot resolve the default branch")
    run(["git", "fetch", "--quiet", rem, dflt], check=False)
    wt = task_wt(slug)
    if Path(wt).exists():
        die(f"{wt} already exists; use attach")
    if run(["git", "worktree", "add", "--quiet", "-b", slug, wt, f"{rem}/{dflt}"], check=False).returncode:
        git("worktree", "add", "--quiet", "-b", slug, wt, dflt)
    exclude(".", ".sessions/")
    exclude(".", ".tmp/")
    os.chdir(wt)
    write(Path(taskdir, "TASK.md"), TASK_SKELETON.format(slug=slug, statement=statement))
    write(Path(taskdir, "logs", "main.md"), "")
    git("add", taskdir)
    git("commit", "--quiet", "-m", commit_msg(f"[{slug}] start task"))
    quiet_push(".")
    kv("WORKTREE", wt)
    kv("BRANCH", slug)


def attach(args):
    if len(args) != 1:
        bad()
    slug = args[0]
    wt = task_wt(slug)
    if not Path(wt).is_dir():
        mc = main_checkout(".")
        run(["git", "-C", mc, "fetch", "--quiet", remote_name(), slug], check=False)
        if git_ok("-C", mc, "show-ref", "--verify", "--quiet", f"refs/heads/{slug}"):
            git("-C", mc, "worktree", "add", "--quiet", wt, slug)
        else:
            git("-C", mc, "worktree", "add", "--quiet", "-b", slug, wt, f"{remote_name()}/{slug}")
        kv("RECREATED", wt)
    kv("WORKTREE", wt)
    kv("BRANCH", current_branch(wt))
    kv("HEAD", git("-C", wt, "rev-parse", "--short", "HEAD"))


def unit_base(args):
    if len(args) != 2:
        bad()
    wt, unit = args
    slug = current_branch(wt)
    if not slug:
        die(f"detached HEAD in {wt}; cannot name the unit's base tag")
    tag = f"{slug}/{unit}-base"
    if not git_ok("-C", wt, "show-ref", "--verify", "--quiet", f"refs/tags/{tag}"):
        git("-C", wt, "tag", tag, "HEAD")
    kv("TAG", tag)
    kv("BASE", git("-C", wt, "rev-parse", tag))


def commit(args):
    if len(args) < 3:
        bad()
    wt, msg, paths = args[0], args[1], args[2:]
    lock = Path(git("-C", wt, "rev-parse", "--path-format=absolute", "--git-dir")) / "task-git.lock"
    with dir_lock(lock):
        git("-C", wt, "add", "--", *paths)
        scan = run([sys.executable, str(Path(__file__).with_name("secrets_scan.py")), "staged", wt], check=False)
        if scan.returncode:
            print(scan.stdout.strip())
            git("-C", wt, "reset", "--quiet", "--", *paths, check=False)
            die("secret scan blocked the commit; nothing was committed or pushed")
        if run(["git", "-C", wt, "diff", "--cached", "--quiet", "--", *paths], check=False).returncode == 0:
            print("NOTHING-TO-COMMIT")
        else:
            git("-C", wt, "commit", "--quiet", "-m", commit_msg(msg), "--", *paths)
            kv("COMMIT", git("-C", wt, "rev-parse", "--short", "HEAD"))
        push_branch(wt)
    budget = int(os.environ.get("TASK_MD_BUDGET", "6144"))
    for p in paths:
        if Path(p).name != "TASK.md":
            continue
        f = Path(wt, p)
        if f.is_file() and f.stat().st_size > budget:
            print(f"WARN: TASK.md {f.stat().st_size} bytes, over {budget}; move decision derivations to "
                  "logs/main.md and feedback text to feedback/ (task-rules, Task folder)")


def push(args):
    push_branch(args[0] if args else ".")


def clone_path(repo):
    name = re.sub(r"\.git$", "", re.split(r"[/:\\]", repo.rstrip("/"))[-1])
    return posix(Path(workspace_root(".")) / name)


def ensure_clone(repo, path):
    if Path(path, ".git").exists():
        return False
    if not re.search(r"[:/\\]", repo):
        die(f"{path} missing; pass a clone URL instead of a bare name")
    git("clone", "--quiet", repo, path)
    return True


def clone(args):
    if len(args) != 1:
        bad()
    path = clone_path(args[0])
    if not ensure_clone(args[0], path):
        if run(["git", "-C", path, "fetch", "--quiet", "--prune", remote_name()], check=False).returncode:
            print(f"WARN: fetch failed for {path}")
    record_created(path)
    kv("PATH", path)
    kv("HEAD", git("-C", path, "rev-parse", "HEAD"))
    kv("DEFAULT", default_branch(path))


def code_open(args):
    if len(args) < 3:
        bad()
    repo, slug, pslug = args[:3]
    clone = clone_path(repo)
    ensure_clone(repo, clone)
    rem = remote_name()
    git("-C", clone, "fetch", "--quiet", "--prune", rem)
    dflt = default_branch(clone)
    frm = args[3] if len(args) > 3 else f"{rem}/{dflt}"
    pnn = pslug.split("-", 1)[0]
    wt = posix(Path(clone).parent / f"{Path(clone).name}-{slug}-{pnn}")
    branch = f"{slug}/{pslug}"
    if Path(wt).is_dir():
        kv("REUSED", wt)
    else:
        git("-C", clone, "worktree", "add", "--quiet", "-b", branch, wt, frm)
    quiet_push(wt)
    record_created(wt)
    kv("WORKTREE", wt)
    kv("BRANCH", branch)
    kv("BASE", git("-C", clone, "rev-parse", frm))
    kv("DEFAULT", dflt)


def detached(repo, at, ref):
    if Path(at).is_dir():
        git("-C", at, "checkout", "--quiet", "--force", "--detach", ref)
    else:
        git("-C", repo, "worktree", "add", "--quiet", "--detach", at, ref)
    record_created(at)


def code_before(args):
    if len(args) != 2:
        bad()
    wt, base = args
    before = posix(Path(tmp_root(wt)) / "worktrees" / f"{Path(real(wt)).name}-before")
    detached(wt, before, base)
    kv("BEFORE", before)
    kv("AT", git("-C", before, "rev-parse", "HEAD"))


def explore(args):
    if len(args) != 3:
        bad()
    repo, ref, name = args
    at = posix(Path(tmp_root(repo)) / "worktrees" / name)
    detached(repo, at, ref)
    kv("WORKTREE", at)
    kv("AT", git("-C", at, "rev-parse", "HEAD"))


def drop_path(d):
    if not Path(d).exists():
        kv("GONE", d)
        return
    r = real(d)
    if "/.tmp/worktrees/" not in r and not r.endswith("-before"):
        die(f"{d} is not a temp worktree (.tmp/worktrees/ or *-before)")
    common = common_dir(d)
    if common:
        run(["git", f"--git-dir={common}", "worktree", "remove", "--force", r], check=False)
    rmtree(r)
    if common:
        run(["git", f"--git-dir={common}", "worktree", "prune"], check=False)
    kv("REMOVED", d)


def drop(args):
    if len(args) != 1:
        bad()
    drop_path(args[0])


def dirty(d):
    return bool(git("-C", d, "status", "--porcelain", check=False))


def safe_to_remove(d):
    if dirty(d):
        return False
    r = run(["git", "-C", d, "rev-parse", "--abbrev-ref", "@{u}"], check=False)
    if r.returncode:
        return not current_branch(d)
    return not git("-C", d, "log", "--oneline", f"{r.stdout.strip()}..", check=False)


def remove_worktree(d, clean_only=False):
    if (clean_only and not dirty(d)) or safe_to_remove(d):
        if run(["git", "-C", d, "worktree", "remove", d], check=False).returncode:
            git("worktree", "remove", d, check=False)
        kv("REMOVED", d)
    else:
        kv("KEPT", f"{d} (uncommitted or unpushed work)")


def code_close(args):
    if len(args) != 1:
        bad()
    remove_worktree(args[0], clean_only=True)


def task_slugs():
    text = git("-C", main_checkout("."), "worktree", "list", "--porcelain")
    return [line[len("branch refs/heads/"):] for line in text.splitlines() if line.startswith("branch refs/heads/")]


def strays(root):
    slugs = task_slugs()
    entries = sorted(Path(root).iterdir())
    clones = [e for e in entries if (e / ".git").is_dir()]
    names = {c.name for c in clones}
    for e in entries:
        if e in clones or e.name.endswith(".git") or e.name == ".task-evidence":
            continue
        known = False
        if (e / ".git").is_file():
            for s in slugs:
                for c in names:
                    if e.name == f"{c}-{s}" or re.fullmatch(re.escape(f"{c}-{s}") + r"-P\d+.*", e.name):
                        known = True
        if not known:
            kv("STRAY", f"{posix(e)} (not a shared clone, a task worktree, or a code worktree)")


def cleanup(args):
    if not args:
        bad()
    slug, finished = args[0], len(args) > 1 and args[1] == "--finished"
    root = Path(workspace_root("."))
    wt = Path(task_wt(slug))
    for d in root.glob(f"*-{slug}-P*-before"):
        drop_path(posix(d))
    if (wt / ".tmp").is_dir():
        wts = wt / ".tmp" / "worktrees"
        if wts.is_dir():
            for d in wts.iterdir():
                drop_path(posix(d))
        rmtree(wt / ".tmp")
        kv("REMOVED", posix(wt / ".tmp"))
    if finished:
        for d in root.glob(f"*-{slug}-P*"):
            if d.is_dir() and re.search(r"-P\d", d.name) and not d.name.endswith("-before"):
                remove_worktree(posix(d), clean_only=True)
        ev = root / ".task-evidence" / slug
        rmtree(ev)
        kv("REMOVED", posix(ev))
        if wt.is_dir() and not same_path(os.getcwd(), wt):
            remove_worktree(posix(wt))
    if wt.is_dir():
        for line in git("-C", posix(wt), "status", "--porcelain").splitlines():
            if line.startswith("?? "):
                kv("UNTRACKED", f"{line[3:]} (commit it, or move it to .tmp/scratch/)")
    strays(root)


def finish(args):
    if len(args) != 1:
        bad()
    slug = args[0]
    wt = task_wt(slug)
    if Path(wt).is_dir():
        quiet_push(wt)
    os.chdir(main_checkout("."))
    if git("status", "--porcelain", "--untracked-files=no"):
        die(f"working tree not clean in {os.getcwd()}")
    dflt = default_branch(".")
    if not dflt:
        die("cannot resolve the default branch")
    if current_branch(".") != dflt:
        die(f"main checkout is not on {dflt}")
    rem = remote_name()
    git("fetch", "--quiet", rem, dflt, slug)
    if run(["git", "merge", "--quiet", "--ff-only", f"{rem}/{dflt}"], check=False).returncode:
        die(f"local {dflt} diverged from {rem}/{dflt}")
    if run(["git", "merge", "--quiet", "--no-ff", "--no-edit", f"{rem}/{slug}", "-m",
            commit_msg(f"[{slug}] merge task into {dflt}")], check=False).returncode:
        die(f"merge into {dflt} conflicted")
    if no_push():
        kv("PUSH-SKIPPED", dflt)
    else:
        if run(["git", "push", "--quiet", rem, f"HEAD:refs/heads/{dflt}"], check=False).returncode:
            die(f"push of {dflt} rejected")
        git("fetch", "--quiet", rem, dflt)
        if git("rev-parse", f"{rem}/{dflt}") != git("rev-parse", "HEAD"):
            die(f"remote {dflt} != HEAD after push")
    kv("FINISHED", f"{slug} merged into {dflt} at {git('rev-parse', '--short', 'HEAD')}")
    cleanup([slug, "--finished"])


COMMANDS = {"init": init, "attach": attach, "unit-base": unit_base, "commit": commit, "push": push, "clone": clone,
            "cleanup": cleanup, "code-open": code_open, "code-before": code_before, "explore": explore,
            "drop": drop, "code-close": code_close, "finish": finish}

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in COMMANDS:
        bad()
    COMMANDS[sys.argv[1]](sys.argv[2:])

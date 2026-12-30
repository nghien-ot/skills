"""Merge request reads and the narrow mutations babysitting is authorized for, on the worktree's provider.

  mrstate.py ci-jobs     <worktree> <sha>               latest CI for <sha>: every job with its class (required |
                                                        allowed-to-fail | manual-or-skipped), downstream pipelines,
                                                        and SELECTED_TERMINAL / SELECTED_FAILED for the required set
  mrstate.py ci-trace    <worktree> <job-id> [lines=150]  tail of a job log
  mrstate.py ci-retry    <worktree> <job-id>            retry one job, read back the replacement job ID, status, and SHA
  mrstate.py bot         <worktree> <iid> <since-iso>   automated-reviewer completion notes updated after <since> (the
                                                        later of the trigger and the SHA's publication):
                                                        ACCEPT, FINDINGS, PENDING, or AMBIGUOUS
  mrstate.py bot-trigger <worktree> <iid>               post the trigger comment and read it back
  mrstate.py mr-state    <worktree> <iid> [<cursor>]    one snapshot for a loop iteration: STATE, HEAD, APPROVED,
                                                        CONFLICTS, PIPELINE, CURSOR, and each comment by someone else
                                                        newer than <cursor> (the CURSOR of the previous snapshot)
  mrstate.py threads     <worktree> <iid>               unresolved threads: discussion, note, author, path:line, body
  mrstate.py note        <worktree> <iid> <note-id>     one comment in full: NOTE, POSITION, BODY
  mrstate.py reply       <worktree> <iid> <discussion> <body-file>   reply in a thread, read back the note
  mrstate.py resolve     <worktree> <iid> <discussion>  resolve a thread, read back its state

Env: BOT_USER_RE (default "bot"), matched case-insensitively against the comment author;
     BOT_DONE_RE (default "Review completed"), BOT_CLEAN_RE (default "No issues found|No actionable findings"),
     BOT_TRIGGER (default "@bot review").
Every body posted is secret-scanned first. Exit 6 with `MANUAL: ...` when the provider has no adapter.
"""
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts"))
from tasklib import die, kv, read, run, usage
from provider import Manual, detect, manual_exit, stamp

SCAN = str(Path(__file__).resolve().parents[2] / "task-rules" / "scripts" / "secrets_scan.py")


def one_line(s, n):
    return (s or "")[:n].replace("\r", " ").replace("\n", " ")


def scanned(body):
    r = run([sys.executable, SCAN, "text"], input=body, check=False)
    if r.returncode:
        sys.stdout.write(r.stdout)
        die("secret scan failed: nothing was posted")
    return body


def ci_jobs(p, sha):
    r = p.ci_jobs(sha)
    if not r["pipeline"]:
        print(f"PIPELINE: none for {sha}")
        return
    kv("PIPELINE", r["pipeline"])
    for j in r["jobs"]:
        print(f"{j['id']}\t{j['stage']}\t{j['name']}\t{j['status']}\tallow_failure={j['allow_failure']}\t{j['class']}")
    for d in r["downstream"]:
        kv("DOWNSTREAM", f"{d['name']} -> pipeline {d['id'] or 'none'} {d['status'] or ''}".rstrip())
    req = [j for j in r["jobs"] if j["class"] == "required"]
    kv("SELECTED_TERMINAL", all(j["status"] in ("success", "failed", "canceled") for j in req))
    kv("SELECTED_FAILED", " ".join(str(j["id"]) for j in req if j["status"] in ("failed", "canceled")))


def bot(p, iid, since):
    who = re.compile(os.environ.get("BOT_USER_RE", "bot"), re.I)
    done = re.compile(os.environ.get("BOT_DONE_RE", "Review completed"), re.I)
    clean = re.compile(os.environ.get("BOT_CLEAN_RE", "No issues found|No actionable findings"), re.I)
    after = stamp(since)
    c = [n for n in p.notes(iid) if who.search(n["author"] or "") and stamp(n["updated"]) > after
         and done.search(n["body"])]
    if not c:
        print(f"PENDING: no completed automated-reviewer note updated after {since}")
    elif len(c) > 1:
        print(f"AMBIGUOUS: {len(c)} candidates: {' '.join(str(n['id']) for n in c)}")
    else:
        n = c[0]
        verdict = "ACCEPT" if clean.search(n["body"]) and n["resolved"] is not False else "FINDINGS"
        m = re.search(r"run[_ -]?id[`*: ]+([A-Za-z0-9_-]+)", n["body"], re.I)
        print(f"{verdict}: note={n['id']} run_id={m.group(1) if m else 'absent'} author={n['author']} "
              f"updated_at={n['updated']} resolved={n['resolved']} commit_id={n['commit'] or 'absent'}")
        kv("BODY", n["body"][:600])


def mr_state(p, iid, cursor):
    me = p.me()
    m = p.get(iid)
    kv("STATE", m["state"])
    kv("HEAD", m["head"])
    kv("DRAFT", m["draft"])
    kv("CONFLICTS", f"{m['conflicts']} ({m['merge_status']})")
    kv("PIPELINE", m["pipeline"])
    a = p.approvals(iid)
    kv("APPROVED", f"{a['approved']} by {','.join(a['by'])}")
    notes = [n for n in p.notes(iid) if not n["system"] and n["author"] != me]
    after = stamp(cursor) if cursor else None
    new = [n for n in notes if after is None or stamp(n["created"]) > after]
    latest = max(notes, key=lambda n: stamp(n["created"]), default=None)
    kv("CURSOR", latest["created"] if latest else (cursor or "1970-01-01T00:00:00Z"))
    kv("NEW_NOTES", len(new))
    for n in sorted(new, key=lambda n: stamp(n["created"])):
        print(f"  note={n['id']} discussion={n['discussion']} {n['author']} {n['path'] or '-'}:{n['line'] or '-'} "
              f"{one_line(n['body'], 200)}")


def threads(p, iid):
    by = {}
    for n in p.notes(iid):
        if n["resolvable"] and not n["system"]:
            by.setdefault(n["discussion"], []).append(n)
    for d, notes in by.items():
        if any(n["resolved"] is False for n in notes):
            for n in notes:
                print(f"{d}\tnote={n['id']}\t{n['author']}\t{n['path'] or '-'}:{n['line'] or '-'}\t"
                      f"{one_line(n['body'], 240)}")


def note(p, iid, note_id):
    found = [n for n in p.notes(iid) if str(n["id"]) == note_id.lstrip("cr")]
    if not found:
        die(f"no comment {note_id} on merge request {iid}")
    n = found[0]
    kv("NOTE", f"{n['id']} discussion={n['discussion']} author={n['author']} created={n['created']} "
               f"resolved={n['resolved']}")
    kv("POSITION", f"{n['path']}:{n['line']}" if n["path"] else "none")
    kv("BODY", "")
    print(n["body"])


def main(argv):
    if len(argv) < 2:
        usage(__doc__)
    cmd, wt, a = argv[0], argv[1], argv[2:]
    if not os.path.isdir(wt):
        die(f"no such worktree {wt}")
    try:
        p = detect(wt)
        if cmd == "ci-jobs" and len(a) == 1:
            ci_jobs(p, a[0])
        elif cmd == "ci-trace" and len(a) in (1, 2):
            n = int(a[1]) if len(a) == 2 else 150
            print("\n".join(p.ci_trace(a[0]).splitlines()[-n:]))
        elif cmd == "ci-retry" and len(a) == 1:
            r = p.ci_retry(a[0])
            print(f"RETRIED: {a[0]} -> {r['id']} status={r['status']} sha={r['sha']} name={r['name']}")
        elif cmd == "bot" and len(a) == 2:
            bot(p, *a)
        elif cmd == "bot-trigger" and len(a) == 1:
            n = p.post_note(a[0], os.environ.get("BOT_TRIGGER", "@bot review"))
            print(f"TRIGGER: note={n['id']} created_at={n['created']} body={n['body']}")
        elif cmd == "mr-state" and len(a) in (1, 2):
            mr_state(p, a[0], a[1] if len(a) == 2 else None)
        elif cmd == "threads" and len(a) == 1:
            threads(p, a[0])
        elif cmd == "note" and len(a) == 2:
            note(p, *a)
        elif cmd == "reply" and len(a) == 3:
            n = p.reply(a[0], a[1], scanned(read(a[2])))
            print(f"REPLIED: note={n['id']} created_at={n['created']}")
        elif cmd == "resolve" and len(a) == 2:
            r = p.resolve(*a)
            print(f"RESOLVED: {r['id']} {r['resolved']}")
        else:
            usage(__doc__)
    except Manual as e:
        manual_exit(e)


if __name__ == "__main__":
    main(sys.argv[1:])

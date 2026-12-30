# Automated reviewers

Read at `babysit-mr`'s review round, when requesting or accepting automated reviewers' results.

The automated reviewers requested in each review round. A tracking repo's rules may override this table.

| Reviewer | Enabled | Trigger |
|----------|---------|---------|
| The automated reviewer | yes | top-level MR note whose whole body is `@bot review` |
| chat reviewer | no, until configured | request in a chat channel you set |

A round is complete when every enabled reviewer has an accepted result for the current SHA, or a recorded unavailability.

## The automated reviewer

`scripts/mrstate.py bot <worktree> <iid> <since-iso>` applies the checklist below and prints `ACCEPT`, `FINDINGS`, `PENDING`, or `AMBIGUOUS`. Pass the later of the trigger time and the SHA's publication time as `<since>`. Check the printed `run_id` yourself: `ACCEPT` with `run_id=absent` is not accepted. `mrstate.py bot-trigger <worktree> <iid>` posts the trigger and reads it back. Set `BOT_USER_RE` when the service user is not named like `bot`.

**Trigger.** Read the existing status note first. If its `updated_at` is later than this SHA's publication and it already passes the checklist, accept it without triggering. Otherwise post exactly one top-level note: `@bot review`. Never post it inside a discussion. Record the note ID, the time, the round, and the SHA.

**Accept** exactly one completion note for the round. It must meet all of these:
- `noteable_type=MergeRequest`, with the MR's project ID and IID;
- the author is the automated reviewer service user;
- `resolved=true`;
- a non-empty `run_id` and a note ID;
- the body contains `Review completed`, plus `No issues found` or `No actionable findings` (one of these phrases alone is not enough);
- `updated_at` is later than both the trigger and the SHA's publication. The automated reviewer updates one note in place, so judge freshness by `updated_at`, never by `created_at` or display order.

Classify the accepted note as `BOT_EXACT_SHA` when it carries a `commit_id` equal to the MR head. Otherwise classify it as `BOT_MR_SCOPED_COMPLETION`, which is accepted only because every check above passed; never report it as SHA evidence. A note from before a push is history.

When the automated reviewer reports findings, they go through classification like any other thread.

**Polling.** Check once per `/loop` iteration (wake-up interval per the `spawn-session` skill, Wait and close out), for up to 30 min from the trigger. Move on as soon as `updated_at` advances to a completed result. At the 30-minute cap, record `REVIEW_SHA_UNVERIFIED`.

**chat reviewer.** Off until configured; when enabled, one canonical thread per MR, one request per round, accept only when the requested and reviewed SHA equal the MR head. Send each request from a fixed template and read it back. Poll once per `/loop` iteration, up to 30 min; record `CHAT_REVIEWER_POLL_CAP_REACHED` at the cap.

## Unavailable reviewers

Before declaring a reviewer unavailable, establish whether the outage is global or specific to this MR: a reviewer's own failure notice (quota, entitlement, refusal) proves unavailability — record it verbatim with its message ID, and stop requesting that reviewer while it holds; the reviewer's event feed (`/users/:id/events`) with no comments project-wide proves a global outage. An absent result is never an approval. Report the round as clean for the reviewers that completed, naming each absent one with its reason.

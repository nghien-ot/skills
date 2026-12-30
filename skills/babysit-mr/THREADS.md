# Evaluating review comments

Every comment gets the same treatment, whoever wrote it: the automated reviewer, a teammate, or a lead. A comment is a **claim** about the code, and you settle it from the code, not from the author's standing. The automated reviewer works from the diff alone and is often wrong about code it cannot see; a human may be right for reasons the diff does not show.

In the pipeline the work splits between two roles. The babysitter states each claim (step 1) in its ledger or H-file and ends the round `changes`; the unit's reviewer settles it (steps 2–4, the **Ruling**) in its review file; the babysitter's next round replies with that ruling (step 4's reply column, Pushback). Standalone, the babysitter does every step itself.

## Per comment

1. **Read the comment in full, then state the claim** in one sentence: what the commenter says is wrong, missing, or better, and on which lines. `mrstate.py note <worktree> <iid> <note-id>` prints one note whole — author, times, resolved flag, position, body — where the listings cut the body off (`mr-state` at 200 characters, `threads` at 240, `bot` at 600).
2. **Ruling: verify it on the current head SHA.** Read the commented hunk, the surrounding code and its callers, and the recorded decisions (the `G` decisions in your brief, `PLAN.md`, `SPEC.md`). When the claim is about behaviour, run the narrowest test or command that shows it. The verification is done when you hold a proof per the `verifiable-evidence` skill (a SHA permalink to the lines, a command and its output, a versioned doc link with the line quoted, or a decision ID) that makes the claim true or false. A claim about language, library, or tool behaviour needs the doc for the version the repo pins plus a minimal run.
3. **Verdict and confidence.** `valid`, `partly valid`, or `invalid`, with a confidence from 0 to 100 that the verdict is right. Keep it under 80 when any part rests on inference rather than on the evidence from step 2, when the commenter may know something the code does not show (a production incident, another team's contract, a plan you cannot see), or when the comment is about taste.
4. **Act** by the first matching row:

   | Case | Action |
   |------|--------|
   | conflicts with a recorded decision, would change one, or is outside what any decision covers | needs-human, `blocking`; no reply |
   | confidence under 80 | needs-human; no reply |
   | `valid` | a finding in the file that ruled (`R<round>-<n>` in the pipeline, `B<round>-<n>` or `H<n>` standalone), with the discussion ID; reply after the fix lands, citing its SHA |
   | `partly valid` | finding for the valid part; reply with the evidence for the part you decline |
   | `invalid` | **push back**: one reply with the evidence, then resolve the thread |
   | a question | reply with the evidence |
   | already fixed, stale, or duplicate | reply with the SHA or the canonical discussion; resolve |

5. **Record** per comment: in the ledger, the discussion ID, author, claim, and reply ID; in the file that ruled (the review file in the pipeline, the ledger standalone), the verdict, confidence, evidence, and action.

## Pushback

A pushback reply states the disagreement in its first sentence, then the evidence (quote the code with its path and line, the command and output, or the decision), then what would change your mind. Write it to the commenter as a peer, in two to five sentences. It goes out only at confidence 80 or more.

When the commenter answers or reopens a pushback, evaluate the answer as a new comment. If it brings new evidence, re-run the steps. If it repeats the position without evidence, or you would push back a second time, it becomes a needs-human item instead: one pushback per thread.

## Needs-human items

Raise each one as `blocking` in the session-result block and the B- or H-file, with:
- the comment, its author, and a link to the discussion;
- your verdict, confidence, and evidence, and what keeps the confidence low;
- the options (accept and fix, push back with a given reply, ask the commenter a given question) and your recommendation.

In standalone mode, ask the user through `hitl` with those options, the discussion link as evidence, and your recommendation marked. Leave the thread unanswered until the user decides; then act on the decision and record it.

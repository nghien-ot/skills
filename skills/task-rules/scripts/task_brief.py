"""Render the brief a unit's sessions need, so no session has to read `TASK.md` or `BIG_PICTURE.md`.

  task_brief.py <task-dir> <unit> [<handoff-path>]

Prints, in this order and nothing else:

  TASK:      the whole task statement, folded onto one line
  UNIT:      the unit and its phase folder
  PATHS:     the paths it owns, in full
  NAMING:    how to name a path so the guard accepts the call
  BINDING:   one line per `G-<n>` decision and per constraint that names this unit, or that names no
             unit at all (a task-wide rule binds every unit)
  FEEDBACK:  each `## Feedback` entry that names this unit's phase; the latest one's `feedback/` file joins READS
  OPEN:      the handoff's open threads, when a handoff is passed
  READS:     the files this unit's step should read first, by absolute path
  SCRATCH:   where this session's temp files, redirects, and backups go
  NOT NEEDED: what this brief replaces

A session that reads this and its own unit files has everything `task-rules` says it needs, so it can
skip `TASK.md` (which grows past 18 KB on a long task) and `BIG_PICTURE.md` entirely. `TASK.md` stays
the source of truth; the brief is a filtered view of it, and is regenerated rather than edited.

Pass `--check` to print only `TOKENS:` and `BUDGET:`, for sizing a brief against its cap.

The cap is 2000 rather than the 1500 a leaner brief would fit in, and an eval is why. At 1500 the
filter had to drop six decisions and cut others mid-rule, and a reader given that brief named five of
the eighteen decisions that bind its unit while a reader given the full `TASK.md` named nine and
correctly marked the rest as not binding. A missing binding costs a wrong plan; the extra 300 tokens
cost 300 per remaining call. Completeness wins, and the cap stays as a guard against runaway growth.
"""
import os
import re
import sys

BUDGET = 2000
UNIT_PATHS = {
    "discover": "discover/",
    "plan": "plans/P<NN>-*/",
    "implement": "implementation/P<NN>-*.md implementation/tests/implement-P<NN>-* implementation/mr/implement-P<NN>-*",
}
PHASE_FOLDER = {"discover": "discover", "plan": "plans", "implement": "implementation"}


def phase_of(unit):
    if unit.startswith("plan-P"):
        return "plan"
    if unit.startswith("implement-P"):
        return "implement"
    if unit == "discover":
        return "discover"
    return None


def read(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read()
    except Exception:
        return ""


def section(text, heading):
    """The body of the first `## <heading>` section, up to the next `## `."""
    m = re.search(r"^##\s+" + re.escape(heading) + r"\s*$(.*?)(?=^##\s|\Z)", text, re.M | re.S)
    return m.group(1).strip() if m else ""


def one_line(text):
    return " ".join(text.split())


def entries(body):
    """Split a bulleted block into top-level entries, keeping nested lines with their bullet."""
    out, cur = [], None
    for line in body.splitlines():
        if re.match(r"^-\s", line):
            if cur is not None:
                out.append(cur)
            cur = [line]
        elif cur is not None:
            cur.append(line)
    if cur is not None:
        out.append(cur)
    return ["\n".join(e) for e in out]


def names_unit(entry, unit, task):
    """Whether a decision binds this unit.

    A decision is scoped to *another* unit only when it names exactly one other unit and not this one -
    that is the shape of "P03 owns this file", which is P03's business. A decision naming several units
    is a bundle or a round ("all nine capped plans", "the remaining plan advisories"), and those bind
    every unit they touch. A decision naming no unit is task-wide.

    Erring toward inclusion is deliberate: a decision that costs a line to include costs a wrong plan to
    leave out, and the session can see for itself which ones bind it.
    """
    pnn = re.search(r"P\d\d", unit)
    others = set(re.findall(r"\bP\d\d\b", entry)) - {pnn.group(0)} if pnn else set()
    if pnn and pnn.group(0) in entry:
        return True
    return len(others) != 1


def gist(entry, limit):
    """A decision list, not a record: the rule itself, then a pointer to the full text.

    `TASK.md` grows past 18 KB on a long task because every `G` entry keeps its whole derivation. A
    session that reads the brief needs the rule, not the derivation, so a long entry is cut at the last
    sentence boundary that fits. Cutting at the *last* boundary rather than the first keeps the rule and
    loses only the trailing reasoning: a first-boundary cut lands inside the parenthetical that cites
    what raised the decision, which on several entries is where the rule begins.
    """
    body = " ".join(entry.split())
    body = re.sub(r"^-\s*", "", body)
    body = re.sub(r"\*\*", "", body)
    if len(body) <= limit:
        return body
    head = body[:limit]
    cut = max(head.rfind(". "), head.rfind("; "))
    return head[:cut + 1] if cut > 120 else head.rsplit(" ", 1)[0] + "…"


def plan_dir(taskdir, unit):
    m = re.search(r"P\d\d", unit)
    plans = os.path.join(taskdir, "plans")
    if not (m and os.path.isdir(plans)):
        return ""
    found = [p for p in sorted(os.listdir(plans)) if p.startswith(m.group(0) + "-")]
    return os.path.join(plans, found[0]) if found else ""


def plan_discoveries(taskdir, unit):
    """The discovery files a plan unit reads first: its scope's row in SCOPES.md, its own by number, and any its plan names.

    `task-plan` step 1 reads `discover/D<NN>-*.md` and nothing else, and the guard hands a plan unit
    that file plus every discovery its `PLAN.md` or `SPEC.md` names by filename (`task_session.py`
    `unit_paths`). The brief named neither, so the child's first read was a guess at the path.
    """
    m = re.search(r"P(\d\d)", unit)
    disco = os.path.join(taskdir, "discover")
    if not (m and os.path.isdir(disco)):
        return []
    names = {p for p in os.listdir(disco) if p.startswith("D" + m.group(1) + "-")}
    scopes = os.path.join(disco, "SCOPES.md")
    row = re.search(r"^\|\s*P" + m.group(1) + r"\s*\|.*$", read(scopes), re.M) if os.path.exists(scopes) else None
    if row:
        names.add("SCOPES.md")
        ids = set(re.findall(r"\bD\d\d\b", row.group(0)))
        names.update(p for p in os.listdir(disco) if p[:3] in ids and p[3:4] == "-")
    d = plan_dir(taskdir, unit)
    for f in (os.path.join(d, n) for n in ("PLAN.md", "SPEC.md")):
        names.update(re.findall(r"D\d\d-[\w-]+\.md", read(f)))
    return [os.path.join(disco, p) for p in sorted(names) if os.path.exists(os.path.join(disco, p))]


def plan_folder(taskdir, unit):
    """The unit's own plan folder, named so the read is the child's first move.

    An implement child is told to read its plan's `PLAN.md`, `SPEC.md`, and `TEST-PLAN.md`
    (`task-implement`), and the guard already hands it `plans/P<NN>-*` (`task_session.py`
    `unit_paths`), but the brief listed only the phase folder's own files. The child went looking
    for the folder instead - it listed the task root's `plans/` and was refused - then read the
    plan by the glob it had to guess. Naming it here costs one line and removes that round trip.
    """
    d = plan_dir(taskdir, unit)
    return [d] if d else []


def owned_paths(taskdir, unit, phase):
    """The unit's own paths in full: relative ones led children to `cd` to the folder, which the guard refuses."""
    m = re.search(r"P\d\d", unit)
    owned = UNIT_PATHS[phase].replace("P<NN>", m.group(0) if m else "P<NN>")
    return " ".join(os.path.join(os.path.abspath(taskdir), p) for p in owned.split())


def scratch_line(taskdir):
    """Where the session's temp files go, so `/tmp` is not the reflex.

    A fix child backed a file up to `/tmp/client.go.orig` before a risky edit; the write passed the guard
    (its Bash scan yields only paths that exist on disk) and the restore from it was refused, so the child
    lost the call it had already spent. The scratch directory is under the task worktree, which the guard
    allows every child to read and write.
    """
    root = os.environ.get("TASK_WORKTREE") or os.path.dirname(taskdir)
    return f"SCRATCH: {os.path.join(root, '.tmp', 'scratch')} — temp files, redirects, and backups belong here."


def feedback_file(taskdir, lines):
    for line in reversed(lines):
        m = re.search(r"feedback/[\w.-]+\.md", line)
        if m:
            path = os.path.join(taskdir, m.group(0))
            return [path] if os.path.exists(path) else []
    return []


def phase_brief(taskdir, phase, task):
    """A coordinator's brief: its phase, the units and their status, and the decisions it must gate on.

    The coordinator's own context was the single largest line in a measured run — 335,000 tokens per
    call over 1,017 calls — because it accumulated every child's narrative. Its brief carries the
    state instead, so the state lives in `SESSIONS.md` and `TASK.md` where it can be re-read cheaply.
    """
    out = ["TASK: " + one_line(section(task, "Task"))]
    rows = [r for r in section(task, "Phases").splitlines() if re.match(r"^\|\s*\w", r)]
    status = " ".join(r.strip() for r in rows)
    out.append(f"PHASE: {phase}   STATUS TABLE: {status}")
    folder = os.path.join(taskdir, PHASE_FOLDER.get(phase, phase))
    out.append(f"FOLDER: {folder}")
    seen, units = set(), []
    for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        m = re.match(r"^(P\d\d)-", name)
        if m and m.group(1) not in seen:
            seen.add(m.group(1))
            units.append(m.group(1))
    if units:
        out.append("UNITS: " + " ".join(units))
    for e in entries(section(task, "Decisions")):
        out.append("BINDING: " + gist(e, 400))
    fb = [e for e in entries(section(task, "Feedback")) if phase in e]
    for e in fb:
        out.append("FEEDBACK: " + gist(e, 300))
    reads = [os.path.join(folder, "SESSIONS.md"), os.path.join(folder, "REPORT.md")] + feedback_file(taskdir, fb)
    out.append("READS: " + " ".join(reads))
    out.append(scratch_line(taskdir))
    out.append("NOT NEEDED: TASK.md, BIG_PICTURE.md, logs/, handoffs/ — this brief and SESSIONS.md carry the state.")
    return out


def is_coordinator():
    """The discover unit shares its name with its phase, so the session name decides the brief.

    A `discover-work-*` child given the coordinator brief was told to read `SESSIONS.md`, which its
    profile denies. Run outside a session (no `TASK_CHILD`), the phase name means the coordinator.
    """
    child = os.environ.get("TASK_CHILD", "")
    return not child or child.startswith("phase-")


def main(argv):
    check = "--check" in argv
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    taskdir, unit = args[0].rstrip("/"), args[1]
    handoff = args[2] if len(args) > 2 else None
    task = read(os.path.join(taskdir, "TASK.md"))
    phase = unit if unit in PHASE_FOLDER else phase_of(unit)
    if phase is None:
        return 0
    folder = os.path.join(taskdir, PHASE_FOLDER[phase])

    if unit in PHASE_FOLDER and is_coordinator():
        out = phase_brief(taskdir, unit, task)
    else:
        out = []
        out.append("TASK: " + one_line(section(task, "Task")))

        out.append(f"UNIT: {unit}  phase={phase}  folder={folder}")
        out.append(f"PATHS: {owned_paths(taskdir, unit, phase)}")
        out.append("NAMING: give every path in full in each command. A `cd` to the task folder, a phase folder, or the "
                   "folder that holds the repos is refused, along with the whole command; use `git -C <full path>` for a repo.")

        binding = [e for e in entries(section(task, "Decisions")) if names_unit(e, unit, task)]
        binding += [e for e in entries(section(task, "Constraints")) if names_unit(e, unit, task)]
        for e in binding[:20]:
            out.append("BINDING: " + gist(e, 600))
        if len(binding) > 20:
            out.append(f"BINDING: …and {len(binding) - 20} more, all in TASK.md § Decisions")

        fb = [e for e in entries(section(task, "Feedback")) if phase in e or unit in e]
        for e in fb:
            out.append("FEEDBACK: " + gist(e, 400))

        if handoff:
            h = read(handoff)
            threads = section(h, "Open threads") or section(h, "Open")
            for line in threads.splitlines():
                if line.strip():
                    out.append("OPEN: " + line.strip())

        reads = []
        for p in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            if p.startswith("P") and unit.endswith(p.split("-")[0]):
                reads.append(os.path.join(folder, p))
        if phase == "implement":
            reads += plan_folder(taskdir, unit)
        elif phase == "plan":
            reads += plan_discoveries(taskdir, unit)
        reads += feedback_file(taskdir, fb)
        out.append("READS: " + " ".join(r for r in reads if os.path.exists(r)))
        out.append(scratch_line(taskdir))
        out.append("NOT NEEDED: TASK.md and BIG_PICTURE.md — this brief carries every decision that binds you.")

    text = "\n".join(out)
    tokens = len(text) // 4
    print(f"TOKENS: {tokens}")
    print(f"BUDGET: {BUDGET}")
    if not check:
        sys.stdout.reconfigure(encoding="utf-8")
        print(text)
    return 0 if tokens <= BUDGET else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

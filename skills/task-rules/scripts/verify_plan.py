"""Mechanical checks for a plan unit's artifact set. Exit 1 with one line per problem; exit 0 when clean.

  verify_plan.py <task-dir> <unit-dir> [<unit-dir>...]

Errors, which the plan must fix before its review:

  cite-out-of-range    a `FILE.md:N` citation past the end of a file in this set
  cite-blank           a `FILE.md:N` citation whose target line is blank
  id-undefined         an AC/RK/TS/DEC/US id referenced but never defined
  id-duplicate         a DEC/RK id defined by more than one heading
  heading-drift        DEC/RK blocks at inconsistent heading levels
  hub-over-budget      PLAN.md over HUB.md's stated line budget
  group-over-limit     the `## Decisions needed` table has more than 5 groups
  us-without-scenario  a US in SPEC.md that TEST-PLAN.md never mentions
  ac-without-scenario  an AC in SPEC.md that TEST-PLAN.md never mentions
  rk-proved-by         a risk register `Proved by` cell that names no scenario of
                       `TEST-PLAN.md`, no monitor, and no rollback step (RISKS.md)

Warnings, printed as counts and not failing the check:

  cite-unresolved      a `path` or `path:line` citation that resolves in no root. A bare basename
                       is resolved against every file in the recorded code clones, so a hit means a
                       stale path, a typo, or a file that does not exist at the recorded revision.

A citation is resolved against the unit directory, the task directory and its phase folders and
their siblings, every skill directory in this repo, and every repo recorded in the tracking repo's
`repo-types.json` (the shared read clone `../<repo-name>` and each of its recorded `paths` keys).

It always prints `FILES:`, `FINDINGS:`, and `WARNINGS:` lines. Pass `--quiet` to print only those
and the verdict, for a report table; `--warn-list` to print each warning's location.
"""
import collections
import glob
import json
import os
import re
import sys

SKILLS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CITE = re.compile(r"`((?:[A-Za-z0-9_.@-]+/)*[A-Za-z0-9_.@-]+\.(?:md|ts|tsx|js|jsx|mjs|cjs|json|yml|yaml|sh|py|html))(?::(\d+(?:\s*[,、]\s*\d+)*)(?:[-–](\d+))?)?`")
ID_KINDS = ("AC", "RK", "TS", "DEC", "US")
DEF_LINE = re.compile(r"^\s*(?:\||#{2,5}\s)")
RK_ROW = re.compile(r"^\|\s*\**RK\d+\b")


def roots(taskdir, unitdir):
    r = [unitdir, taskdir]
    for sub in ("discover", "plans", "implementation"):
        d = os.path.join(taskdir, sub)
        if os.path.isdir(d):
            r.append(d)
            r += [p for p in glob.glob(os.path.join(d, "*")) if os.path.isdir(p)]
    r += [p for p in glob.glob(os.path.join(SKILLS, "*")) if os.path.isfile(os.path.join(p, "SKILL.md"))]
    workspace = os.path.dirname(os.path.dirname(os.path.abspath(taskdir)))
    for base in (taskdir, os.path.join(workspace, "notes")):
        f = os.path.join(base, "repo-types.json")
        if not os.path.isfile(f):
            continue
        try:
            recorded = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        for name, info in recorded.items():
            clone = os.path.join(workspace, name)
            if os.path.isdir(clone):
                r.append(clone)
                for sub in (info.get("paths") or {}):
                    p = os.path.join(clone, sub)
                    if os.path.isdir(p):
                        r.append(p)
    return [x for x in dict.fromkeys(r) if os.path.isdir(x)]


def basenames(rootlist):
    """Every file name reachable in the roots, so a bare-basename citation can be resolved."""
    index = {}
    for r in rootlist:
        try:
            import subprocess
            out = subprocess.run(["git", "-C", r, "ls-files"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
            names = out.stdout.split() if out.returncode == 0 else []
        except Exception:
            names = []
        if not names:
            names = [os.path.relpath(p, r) for p in glob.glob(os.path.join(r, "**", "*"), recursive=True)
                     if os.path.isfile(p) and ".git/" not in p]
        for n in names:
            index.setdefault(os.path.basename(n), []).append(os.path.join(r, n))
    return index


def locate(tgt, files, unitdir, rootlist, index):
    """The real file a citation names, or None.

    A path-qualified citation (`P01/PLAN.md`) resolves by its full relative path against the roots, and
    its `P<NN>` prefix matches the sibling plan directory whatever slug follows. Resolving it by
    basename instead line-checks the unit's own same-named file, which is how eight findings in one eval
    turned out to be false positives: `P01/APPENDIX-D-DECISIONS.md:48` is not blank, but this unit's own
    `APPENDIX-D-DECISIONS.md:48` is.
    """
    if "/" in tgt:
        for r in rootlist:
            if os.path.exists(os.path.join(r, tgt)):
                return os.path.join(r, tgt)
        pre, rest = tgt.split("/", 1)
        for r in rootlist:
            for cand in sorted(glob.glob(os.path.join(r, pre + "-*", rest))) + sorted(glob.glob(os.path.join(r, pre, rest))):
                if os.path.isfile(cand):
                    return cand
        return None
    if tgt in files:
        return os.path.join(unitdir, tgt)
    hits = index.get(os.path.basename(tgt))
    return hits[0] if hits else None


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def scenario_ids(files):
    """The scenario ids TEST-PLAN.md defines, read from its scenario-strength table."""
    ids = set()
    inside = False
    for line in (files.get("TEST-PLAN.md") or []):
        row = cells(line)
        if not row:
            continue
        if not inside:
            if row[0].lower() == "scenario" and "proves" in [c.lower() for c in row]:
                inside = True
            continue
        if not line.startswith("|"):
            break
        ids.update(re.findall(r"[A-Z]{1,3}\d+", row[0]))
    return ids


def proved_by(files):
    """RISKS.md: each register row's `Proved by` resolves to a scenario, a monitor, or a rollback step.

    A bare decision id is not a proof, and neither is a cross-reference to an appendix: both cost a
    review round.
    """
    ids = scenario_ids(files)
    if not ids:
        return []
    pat = re.compile(r"\b(?:" + "|".join(sorted(ids)) + r")\b")
    out = []
    for name, lines in sorted(files.items()):
        idx = None
        for line in lines:
            heads = [c.lower() for c in cells(line)]
            if "id" in heads and "proved by" in heads:
                idx = heads.index("proved by")
                break
        if idx is None:
            continue
        for i, line in enumerate(lines, 1):
            if not RK_ROW.match(line):
                continue
            row = cells(line)
            if idx >= len(row):
                continue
            cell = row[idx]
            if not cell.strip("\u2014-\u2013 "):
                continue
            low = cell.lower()
            if "monitor" in low or "rollback" in low or "not testable" in low:
                continue
            if pat.search(cell):
                continue
            out.append(f"rk-proved-by {name}:{i} {row[0].strip('*')} `Proved by` is `{cell[:60]}`; "
                       "RISKS.md wants a scenario named in TEST-PLAN.md, a monitor, or a rollback step")
    return out


def check(unitdir, taskdir, rootlist, index, quiet, warn_list):
    files = {os.path.basename(p): open(p, encoding="utf-8", errors="replace").read().splitlines()
             for p in sorted(glob.glob(os.path.join(unitdir, "*.md")))}
    problems, warns = [], []

    for name, lines in files.items():
        for i, line in enumerate(lines, 1):
            for m in CITE.finditer(line):
                tgt, lo, hi = m.group(1), m.group(2), m.group(3)
                real = locate(tgt, files, unitdir, rootlist, index)
                if real is None:
                    warns.append(f"cite-unresolved {name}:{i} -> {tgt}")
                    continue
                if not (real == taskdir or real.startswith(taskdir + "/")):
                    continue  # a code file: it resolves, but its line numbers come from another revision
                target = open(real, encoding="utf-8", errors="replace").read().splitlines()
                n = len(target)
                # A citation may name a list (`TASK.md:79,81`) or a range (`PLAN.md:120-140`). Both are
                # checked, because an eval found a unit citing `TASK.md:79,81` where both lines are blank.
                numbered = [int(x) for x in re.split(r"\s*[,、]\s*", lo)] if lo else []
                if hi:
                    numbered.append(int(hi))
                for num in numbered:
                    if num > n:
                        problems.append(f"cite-out-of-range {name}:{i} -> {tgt}:{num} (file has {n} lines)")
                    elif not target[num - 1].strip():
                        problems.append(f"cite-blank {name}:{i} -> {tgt}:{num} (target line is blank)")

    for kind in ID_KINDS:
        defined, refs = set(), collections.Counter()
        for lines in files.values():
            for line in lines:
                if DEF_LINE.match(line):
                    defined.update(re.findall(r"\b" + kind + r"\d+\b", line))
                for tok in re.findall(r"\b" + kind + r"\d+\b", line):
                    refs[tok] += 1
        missing = sorted(t for t in refs if t not in defined)
        if missing:
            problems.append(f"id-undefined {kind}: referenced, never defined -> {', '.join(missing[:10])}")

    for kind in ("DEC", "RK"):
        seen = collections.defaultdict(list)
        levels = collections.Counter()
        for name, lines in files.items():
            for line in lines:
                m = re.match(r"^(#{2,4})\s+\**" + kind + r"(\d+)\b", line)
                if m:
                    seen[(name, m.group(2))].append(name)
                    levels[len(m.group(1))] += 1
        for (name, num) in sorted(seen):
            if len(seen[(name, num)]) > 1:
                problems.append(f"id-duplicate {kind}{num} in {name}")
        if len(levels) > 1:
            problems.append(f"heading-drift {kind} blocks use levels {dict(sorted(levels.items()))}")

    hub = files.get("PLAN.md")
    if hub:
        budget = 150
        try:
            text = open(os.path.join(SKILLS, "task-plan", "HUB.md"), encoding="utf-8").read()
            m = re.search(r"[Aa]bout (\d+) lines", text)
            if m:
                budget = int(m.group(1))
        except Exception:
            pass
        if len(hub) > budget:
            problems.append(f"hub-over-budget PLAN.md has {len(hub)} lines, HUB.md budget about {budget}")

    if hub:
        rows, inside = 0, False
        for line in hub:
            if re.match(r"^##\s+Decisions needed", line):
                inside = True
                continue
            if inside and re.match(r"^##\s", line):
                break
            if inside and re.match(r"^\|\s*(?:[🟢🟡🔴]\s*)?\**DEC\d+", line):
                rows += 1
        if rows > 5:
            problems.append(f"group-over-limit Decisions needed has {rows} groups, HUB.md allows 3-5")

    spec, tp = files.get("SPEC.md"), files.get("TEST-PLAN.md")
    if spec and tp:
        tptext = "\n".join(tp)
        for kind, label in (("US", "us-without-scenario"), ("AC", "ac-without-scenario")):
            ids = sorted(set(re.findall(r"\b" + kind + r"\d+\b", "\n".join(spec))))
            miss = [i for i in ids if i not in tptext]
            if miss:
                problems.append(f"{label} {', '.join(miss[:10])}")

    problems += proved_by(files)

    print(f"FILES: {len(files)}")
    print(f"FINDINGS: {len(problems)}")
    print(f"WARNINGS: {len(warns)}")
    if not quiet:
        for p in problems:
            print(p)
    if warn_list or not quiet:
        for w in warns[:10 if not warn_list else len(warns)]:
            print("warn " + w)
        if not warn_list and len(warns) > 10:
            print(f"warn ... and {len(warns) - 10} more (--warn-list for all)")
    if not problems:
        print("VERIFIED: clean")
    return len(problems)



def main(argv):
    quiet = "--quiet" in argv
    warn_list = "--warn-list" in argv
    args = [a for a in argv if not a.startswith("--")]
    if len(args) < 2:
        print(__doc__)
        return 2
    taskdir, units = args[0], args[1:]
    rootlist = roots(taskdir, units[0])
    index = basenames(rootlist)
    print(f"ROOTS: {len(rootlist)}")
    total = 0
    for unit in units:
        print(f"UNIT: {os.path.basename(unit.rstrip('/'))}")
        total += check(unit, taskdir, rootlist, index, quiet, warn_list)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

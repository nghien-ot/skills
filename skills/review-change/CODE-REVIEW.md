# Two-axis review

The review covers the diff between the fixed point and `HEAD` on two separate axes:
- **Standards:** does the change follow the repo's documented standards?
- **Spec:** does it do what its spec asked?

Each axis runs as its own parallel subagent, so neither colours the other. Report them side by side, and never merge or rerank findings across axes: a change can pass one and fail the other.

## 1. Pin the inputs

- The diff: `git diff <fixed-point>...HEAD`, plus `git log <fixed-point>..HEAD --oneline`. In the task worktree, add `-- <unit paths>` to both, so the diff holds only this unit's work. Check first that the ref resolves and the diff is non-empty; a bad ref or an empty diff fails here, not inside the subagents.
- The spec: the source named in `review-change` step 1.
- The standards: every file that documents how work should be written (`CODING_STANDARDS.md` and `CONTRIBUTING.md` when present, `AGENTS.md`/`CLAUDE.md`, linters' docs, and `task-rules` for pipeline artifacts), plus the smell baseline below for code.

## 2. Smell baseline (code only)

These apply even when the repo documents nothing. A documented repo standard always wins, so suppress a smell the repo endorses. Each smell is a judgement call ("possible Feature Envy"), never a hard violation. Skip anything tooling already enforces.

- **Mysterious Name:** a name that doesn't reveal what it does or holds → rename it.
- **Duplicated Code:** the same logic shape in more than one hunk → extract it and call it from both.
- **Feature Envy:** a method using another object's data more than its own → move it there.
- **Data Clumps:** the same fields or params always travelling together → bundle them into a type.
- **Primitive Obsession:** a primitive standing in for a domain concept → give it a small type.
- **Repeated Switches:** the same switch on the same type in several places → polymorphism, or one shared map.
- **Shotgun Surgery:** one logical change scattered across many files → gather it into one module.
- **Divergent Change:** one module edited for unrelated reasons → split it.
- **Speculative Generality:** abstractions or hooks the spec doesn't need → delete them.
- **Message Chains:** long `a.b().c().d()` navigation → hide the walk behind one method.
- **Middle Man:** something that mostly delegates onward → call the real target.
- **Refused Bequest:** a subclass ignoring most of what it inherits → use composition.

## 3. Run both axes in parallel

Brief each subagent per `DELEGATION.md`, as an independent-review track blind to the worker's reasoning.

- **Standards:** the diff command, the commit list, the standards files, and the smell baseline pasted in full. "Report, per file or hunk: (a) each violation of a documented standard, citing the file and rule; (b) each baseline smell, naming it and quoting the hunk. Mark documented breaches `hard` and smells `judgement`. Under 400 words."
- **Spec:** the diff command, the commit list, and the spec path. "Report: (a) requirements missing or partial; (b) behaviour nobody asked for (scope creep); (c) requirements implemented wrongly; (d) for code, an MR over the size or seam limits in `task-plan/BOUNDARIES.md`, or dead code (a helper, stub, or branch nothing in the MR calls), with the split it should take. Quote the spec line for each. Under 400 words."

## 4. Aggregate

Put the two reports under `## Standards` and `## Spec`, lightly cleaned. End with a count per axis and the worst issue within each axis; never name a single winner across them. In a task-pipeline unit this file is a loop document under the `task-rules` cap (Loop documents), which counts the preamble and rulings too; compress each axis to its decisions, since the derivation stays in the log.

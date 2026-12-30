# Test-driven changes

Read before changing code in an implement unit or a standalone fix.

Every code change in the pipeline follows the red → green loop at the spec's agreed seams.

## Good tests

- A test verifies behaviour through a public interface, never through implementation details, so it survives a refactor. A good test reads like a specification ("user can check out with a valid cart").
- A **seam** is the public boundary where you observe behaviour without reaching inside. Tests live only at the seams agreed in `SPEC.md` (testing decisions) and `TEST-PLAN.md`. A seam that isn't agreed there gets no test; raise it as a finding instead.
- Expected values come from an independent source of truth: a known-good literal, a worked example, the spec. They are never recomputed the way the code computes them.
- Mock only at system boundaries (network, clock, third-party services), never your own collaborators.
- Use the repo's domain vocabulary (its glossary, if one exists) in test names, and respect its ADRs.

Anti-patterns to reject:
- **Implementation-coupled:** mocks internal collaborators, tests private methods, or verifies through a side channel (querying the DB instead of using the interface). The tell: the test breaks on a refactor while behaviour stays the same.
- **Tautological:** the assertion passes by construction (`expect(add(a, b)).toBe(a + b)`).
- **Horizontal slicing:** all the tests first, then all the code. Work in vertical slices instead.

## The loop

1. **Red:** write one failing test at one seam, run it, and watch it fail for the expected reason.
2. **Green:** write only enough code to pass it; nothing speculative.
3. Repeat, one seam and one test per cycle. Each test is a tracer bullet that responds to what the previous cycle taught you.

Refactoring is not part of the loop; it belongs to review. Run the typecheck and the single test file often, and the full suite once at the end. For a bug fix, the regression test goes red on the original bug before the fix (see `DIAGNOSE.md`).

## Full suites

Other tasks share this machine, so run full suites one worktree at a time, the before worktree included, with your app servers stopped, and cap the runner's workers (jest: `--maxWorkers=4`) while the 1-minute load (`uptime`) is above the core count or free memory (macOS: `memory_pressure -Q`) is under 40%. On low memory the machine stops other sessions' background commands, so a coordinator loses its wait on you. A test that fails only under load counts as passed once it passes rerun alone; report both runs. A hung run never exits, so nothing wakes you: beside each suite or build you leave in the background, keep one `Monitor` that prints a line when the run's output file has not grown for 5 minutes. When it prints and the run's processes use no CPU, stop that run, rerun it alone, and report the hang.

When one background run must start after another, put both in one script, in order. If the first is already running, save its PID when you launch it and wait with `while kill -0 <pid> 2>/dev/null; do sleep 3; done`, under a time limit that prints which run it gave up on. The PID is the only safe signal: `pgrep -f <text>` also matches every other shell whose command contains that text, so two such waits hold each other forever, and a hand-typed done marker hangs when it is misspelt.

## Done

Every behaviour in the spec has a test that went red and then green at an agreed seam, the full suite and the typecheck pass, and every commit is pushed to the task's code branch (`task_git.py push`).

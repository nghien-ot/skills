# Test-driven changes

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

## Done

Every behaviour in the spec has a test that went red and then green at an agreed seam, the full suite and the typecheck pass, and every commit is pushed to the task's code branch (`task_git.py push`).

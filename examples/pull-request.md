# Example PR · Preserve an explicit zero retry count

This fictional PR demonstrates the standard profile with the [project configuration](../.dual-agent.toml).
The example uses synthetic SHAs and issue numbers.

## Issue and implementation

Issue #41 asks the service to accept zero retries. A missing value still means three retries.
Astra added a public configuration test. It failed with three retries for zero. The first change
replaced a truthiness check with an explicit value check. Reverting that change reproduced the failure.

## Code review — round 1

Base branch `main`. Full review at `1111111111111111111111111111111111111111`.
The orchestrator dispatched fresh Opus sessions for each axis.

- **Correctness, F2, major, 97.** Timeout failures bypass retries in a separate batch worker.
  The orchestrator deferred this pre-existing defect to #42.
- **Spec, F3, minor, 90.** A comment described zero as the default. The Engineer corrected
  the comment alongside F1. Correctness will verify F3.
- **Spec, F1, major, 98.** The first fix also treated a missing key as zero. Issue #41 requires three.
  The Engineer added a failing test for a missing key and applied the default only on absence.

## Code review — round 2

Delta from `1111111111111111111111111111111111111111` to `2222222222222222222222222222222222222222`.

- **Spec.** A fresh Opus reviewer verified F1 with the absent-key and explicit-zero cases.
- **Correctness.** A separate Opus reviewer verified F3 and checked the delta for new regressions and found none.

All tests passed on the second SHA. The orchestrator included the [round summary](review.json)
in the final review comment. The service change falls outside the high-stakes domain.
The team squash-merged the PR and closed #41. Issue #42 stayed open.

Run the local check from this repository with the example's final SHA and existing issue number.

```bash
./daw verify examples/review.json --head 2222222222222222222222222222222222222222 --issue 42
```

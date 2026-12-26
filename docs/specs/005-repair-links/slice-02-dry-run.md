---
status: ready
tests: acceptance/test_005_02.py
needs: 005-01
---

# 005-02: See what would be corrected

`mdlinks --fix --dry-run docs` shows what `--fix` would do.

## Acceptance Criteria

1. It prints the lines of `--fix` with `would be` for `now`: `index.md:3: setup.md: would be guide/setup.md`. The file stays as it was.
2. If there is something that it would correct, the exit code is 1.
3. `--dry-run` without `--fix` is a wrong use of the command: exit code 2 and a message.

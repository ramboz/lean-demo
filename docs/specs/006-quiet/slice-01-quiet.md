---
status: ready
tests: acceptance/test_006_01.py
---

# 006-01: Problems are not printed

`mdlinks --quiet docs` only ends with the exit code.

## Acceptance Criteria

1. With `--quiet`, nothing is printed on stdout, also together with `--json`.
2. The exit code is the same as without it.
3. What goes to stderr stays: the line of `--summary`, and the messages about a folder that isn't there or has no Markdown files.
4. Without `--quiet`, everything is as today.

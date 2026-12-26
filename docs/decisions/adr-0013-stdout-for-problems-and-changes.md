---
status: proposed
---

# ADR-0013: stdout is for problems and, with `--fix`, for changes

Would replace [ADR-0007](adr-0007-stdout-is-for-problems.md).

## Context

Slice 005-01 prints each change as `path:line: link: now target`, and its acceptance test reads these lines from stdout. ADR-0007 allows only problems there.

## Decision

- stdout holds the problems and, with `--fix`, the changes (`would be` with `--dry-run`): one line for each, in the order of ADR-0003.
- With `--json`, a change is an object in the same array with the same four keys. `problem` is `now target` or `would be target`.
- Without problems or changes, the plain form prints nothing there.
- Everything else goes to stderr. No colours in either.

## Options rejected

- **Changes on stderr.** It goes against slice 005-01, and a script could not tell them from messages.
- **An extra key in JSON for changes.** Slice 004-01 asks for exactly four keys.

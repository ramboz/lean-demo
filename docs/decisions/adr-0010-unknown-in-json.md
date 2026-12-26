---
status: proposed
---

# ADR-0010: How `--json` shows what is unknown

## Context

Slice 004-01 gives the keys of an object for a broken link. ADR-0004 says that every form of output shows what is unknown, and the slice doesn't say
how. Tools will come to depend on the form.

## Decision

- Unknown things are objects in the same array, with the same four keys, in the order of the plain output.
- `problem` is `unknown: reason`, as in the plain line.
- For a whole file or folder, `line` and `link` are `null`.
- A folder without Markdown files gives `[]` and exit code 2. A folder that isn't there, or a wrong option, gives nothing on stdout.

## Options rejected

- **An extra key, such as `unknown`.** The slice asks for exactly four keys.
- **Leave them out, or put them on stderr.** ADR-0004 and ADR-0007 rule that out.

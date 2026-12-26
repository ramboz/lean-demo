---
status: proposed
---

# ADR-0008: In JSON, what is unknown is an object like the others

## Context

ADR-0004 wants every form of output to show what is unknown. Slice 004-01 only describes the object for a broken link. Tools will depend on the shape,
so it is hard to change later.

## Decision

The array of `--json` holds one object for each line of the plain output, with the keys `path`, `line`, `link` and `problem`. For what is unknown,
`problem` starts with `unknown: `. For a whole file or folder, `line` and `link` are `null`.

## Options rejected

- **Leave unknown out, or name it on stderr.** A folder with an unreadable file would give `[]`.
- **An extra key such as `unknown`.** The slice asks for exactly four keys.
- **An object around two arrays.** The slice asks for one array.

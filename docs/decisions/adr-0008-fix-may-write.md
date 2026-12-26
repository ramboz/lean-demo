---
status: proposed
---

# ADR-0008: mdlinks writes only with `--fix`, and only link targets

Replaces ADR-0001.

## Context

Slice 003-02 has `--fix` correct links to moved files in place, which ADR-0001 forbids under any option.

## Decision

- Without `--fix`, or with `--dry-run`, mdlinks writes, moves and deletes nothing in the folder it checks.
- With `--fix`, it changes only the targets of broken links, in Markdown files that it could read. All other bytes stay.
- It never writes through a symlink to a file outside the folder.
- No cache, report or backup stays behind.
- A file that can't be written is reported, and the exit code is 2.

## Options rejected

- **Keep ADR-0001 and only suggest corrections.** Files stay safe, but slices 003-02 and 003-03 would need a new plan.
- **Print a patch for another tool.** mdlinks stays read-only, but stdout would no longer match ADR-0003 and the slice's criterion 2.

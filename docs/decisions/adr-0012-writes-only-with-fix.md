---
status: proposed
---

# ADR-0012: mdlinks writes only with `--fix`, and only link targets

Would replace [ADR-0001](adr-0001-only-reads.md).

## Context

Slice 005-01 has `--fix` correct links in place. ADR-0001 forbids any writing, whatever the options are.

## Decision

- Without `--fix`, and with `--dry-run`, mdlinks never writes, moves or deletes anything in the folder it checks.
- With `--fix`, it changes only the targets of links, in Markdown files that it could read. Every other byte stays, including a byte order mark and line ends.
- It creates no backups, caches or reports. Undoing is left to version control, and the README says so.
- If a file or folder can't be searched, so that "exactly one file of that name" isn't certain, the link is not changed.
- A file that can't be written is reported, and the exit code is 2.

## Options rejected

- **Keep ADR-0001, and print corrections for another tool to apply.** It does not meet slice 005-01.
- **Keep backups.** They show up in people's commits.

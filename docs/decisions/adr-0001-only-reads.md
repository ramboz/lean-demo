---
status: accepted
---

# ADR-0001: mdlinks only reads

## Context

People run mdlinks on work they haven't committed yet, in editors and in CI. A checker that also writes has to be trusted with every file it sees, and a
mistake in it costs somebody's text.

## Decision

mdlinks never writes, moves or deletes anything in the folder it checks, whatever the options are. That includes caches and reports. What it finds, it
prints. A person or another tool changes the files.

## Options rejected

- **Write only when an option asks for it.** Then nobody can tell from "we run mdlinks" whether files are safe, and it needs a backup, an undo and care
  with encodings and line ends.
- **A cache beside the files.** It shows up in people's commits, and a check takes less than a second.

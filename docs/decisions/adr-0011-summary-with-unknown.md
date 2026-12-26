---
status: proposed
---

# ADR-0011: How `--summary` counts what is unknown

## Context

Slice 004-02 gives the line for links that are fine or broken. ADR-0004 says that a count names the unknown apart, and the slice doesn't say how. Scripts
may come to read the line.

## Decision

- After `N broken` comes `, K link(s) unknown` for links that couldn't be checked, then `, K file(s) or folder(s) unknown` for what couldn't be read.
  Each part is left out if it is 0.
- A Markdown file that can't be read counts as a file. Its links are not counted.

## Options rejected

- **One number for both.** It mixes links with files.
- **Always show `0 unknown`.** The slice gives the line without it.

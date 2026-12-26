---
status: ready
---

# Spec 005: Repairing links

## Why

When a file moves, all links to it break at once, and somebody has to correct them one by one.

## What is in

Correcting links to a file that has moved.

## What is not

Correcting links to headings.

## Slices

| Slice | What | Needs |
|---|---|---|
| 005-01 | [Links to a file that has moved are corrected](slice-01-correct-links.md) |  |
| 005-02 | [See what would be corrected](slice-02-dry-run.md) | 005-01 |

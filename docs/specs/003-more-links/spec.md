---
status: ready
---

# Spec 003: More links, and repairing them

## Why

mdlinks sees only links with the target beside the text. Long documents often keep the targets apart, at the end of the file. And when a file moves, all
links to it break at once, and somebody has to correct them one by one.

## What is in

Links with the target elsewhere in the file. Correcting links to a file that has moved.

## What is not

Links in HTML, such as `<a href>`. Correcting links to headings.

## Slices

| Slice | What | Needs |
|---|---|---|
| 003-01 | [Links with the target elsewhere in the file](slice-01-references.md) |  |
| 003-02 | [Links to a file that has moved are corrected](slice-02-correct-links.md) |  |
| 003-03 | [See what would be corrected](slice-03-dry-run.md) | 003-02 |

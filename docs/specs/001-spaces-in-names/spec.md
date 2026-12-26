---
status: ready
---

# Spec 001: Names with spaces

## Why

mdlinks says `my%20notes.md: no such file`, but the file `my notes.md` is there, and the link works on GitHub. In a link, a space and many other
characters are written as `%` and two hex digits. mdlinks looks for a file with the `%20` in its name.

## What is in

Links and images to files whose names have such characters.

## What is not

The part of a link after `#`, which mdlinks doesn't look at yet.

## Slices

| Slice | What | Needs |
|---|---|---|
| 001-01 | [Fix links to files with a space in their name](slice-01-encoded-names.md) |  |

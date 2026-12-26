---
status: done
tests: acceptance/test_001_01.py
---

# 001-01: Fix links to files with a space in their name

In a link, `%20` stands for a space. mdlinks takes it literally and reports a file that is there.

## Acceptance Criteria

1. With a file `my notes.md`, `[n](my%20notes.md)` is fine: nothing is printed, and the exit code is 0. So is `[n](<my notes.md>)`, as today.
2. This holds for each character written that way, for folders and for images: `caf%C3%A9.md` is the file `café.md`, `old%20files/a.md` is `a.md` in the
   folder `old files`, and `![p](my%20picture.png)` is `my picture.png`.
3. A name is decoded once: `100%2525.md` is the file `100%25.md`, not `100%.md`.
4. `%23` is a `#` in the name of the file, not the start of a heading: `c%23.md` is the file `c#.md`. With only a file `c` there, it is broken.
5. A link to a file that isn't there is still reported as `no such file`, with exit code 1: `[n](no%20notes.md)` without a file `no notes.md`.

## Notes

`check_link` decodes only the part before `#`, after splitting. Problems still show the link as written (ADR-0003), so code that changes a link
or reads its heading has the encoded text.

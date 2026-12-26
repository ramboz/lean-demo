---
status: ready
tests: acceptance/test_005_01.py
---

# 005-01: Links to a file that has moved are corrected

After `setup.md` has moved to `guide/setup.md`, `mdlinks --fix docs` corrects the links to it.

## Acceptance Criteria

1. With `--fix`, a link to a file that isn't there, while exactly one file of that name is somewhere in the folder, is changed in place to point to that
   one. `[s](setup.md)` in `index.md` becomes `[s](guide/setup.md)`, and in `notes/a.md` it becomes `[s](../guide/setup.md)`.
2. Each change is printed as `index.md:3: setup.md: now guide/setup.md`. If nothing broken is left, the exit code is 0.
3. With no file of that name, or with two or more, the link stays as it is and is reported as `no such file`, with exit code 1.
4. All else in the file stays as it was, byte for byte: what comes after `#`, titles, and line ends of Windows.
5. Without `--fix`, everything is as today.

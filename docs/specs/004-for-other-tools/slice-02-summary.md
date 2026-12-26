---
status: done
tests: acceptance/test_004_02.py
needs: [003-01, 004-01]
---

# 004-02: A line that sums up

`mdlinks --summary docs` also says how much was looked at.

## Acceptance Criteria

1. It prints one line more, `4 links in 2 files, 1 broken`, after the problems.
2. For one, it is `1 link in 1 file`. Without problems it is printed too: `2 links in 1 file, 0 broken`.
3. The number of files is that of the Markdown files. The number of links is that of the links and images in them that mdlinks checks: links with a scheme and links in
   code don't count, a link that is there twice counts twice, `[guide]: guide.md` counts as one, and so does each use of a name that has no such line.
4. With `--json` as well, the line is printed too, and stdout can still be read as the same JSON.
5. The exit code is the same as without `--summary`.
6. Without `--summary`, everything is as today.

## Notes

- The line goes to stderr, with and without `--json` (ADR-0007), after stdout is flushed.
- How the line names what is unknown is a proposed decision, ADR-0011, for the owner to accept or change.

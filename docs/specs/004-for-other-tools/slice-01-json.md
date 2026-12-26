---
status: ready
tests: acceptance/test_004_01.py
---

# 004-01: The results as JSON

`mdlinks --json docs` prints the results as data.

## Acceptance Criteria

1. It prints one JSON array, with one object for each broken link and exactly these keys. For `guide.md:3: setup.md: no such file`:
   `{"path": "guide.md", "line": 3, "link": "setup.md", "problem": "no such file"}`. `line` is a number, the others are texts.
2. The order is that of the plain output.
3. If all is well, it prints `[]`.
4. The exit code is 1 with a broken link and 0 if all is well, as without `--json`.
5. Names with other letters, such as `café.md`, come back right when the output is read as UTF-8, whatever the terminal is set to.
6. Without `--json`, everything is as today.

## Notes

- What is unknown is in the array too, as ADR-0004 asks, with `line` and `link` `null` for a whole file or folder. That goes beyond criterion 1, which
  only describes broken links. The owner has yet to accept this shape: `docs/decisions/adr-0008-unknown-in-json.md`.
- For 004-02: the JSON is printed in `cli.py`, and nothing else may go to stdout with it.

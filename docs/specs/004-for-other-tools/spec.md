---
status: ready
---

# Spec 004: Output for other tools, and a count

## Why

Editors and CI jobs want the results as data rather than as lines to take apart. And people ask how much was looked at, as no output can also mean that
nothing was found to check.

## What is in

`--json` and `--summary`.

## What is not

Other formats, such as SARIF or JUnit. Writing the results to a file: the shell can do that.

## Slices

| Slice | What | Needs |
|---|---|---|
| 004-01 | [The results as JSON](slice-01-json.md) |  |
| 004-02 | [A line that sums up](slice-02-summary.md) | 003-01, 004-01 |

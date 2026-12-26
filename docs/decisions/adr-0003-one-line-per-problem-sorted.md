---
status: accepted
---

# ADR-0003: One line per problem, sorted, with paths from the given folder

## Context

People compare the output of two runs, and editors jump to the place that a line names. Both need output that is the same on every computer.

## Decision

- A line is `path:line: link: what is wrong`. The path starts at the folder that was given and has forward slashes on every system. The link is shown as
  it is written in the file, without the `<>` around it, so that searching the file for it finds it.
- The order is by path, compared as plain text, then by line, then by place in the line. It doesn't depend on the order in which mdlinks finds things.

## Options rejected

- **Full paths.** They differ from one computer to the next, and show the user's name in public CI logs.
- **Grouped by kind of problem.** An author goes through a file from top to bottom.

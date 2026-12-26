---
status: accepted
---

# ADR-0004: What can't be read is unknown, never fine and never broken

## Context

A checker can skip a file that it can't read, such as one in an old encoding. The folder then passes, and nobody learns that the links in that file were
never looked at.

## Decision

What mdlinks can't read, it reports as `unknown`, with the reason. For a file or a folder the line is `path: unknown: reason`. If a link can't be checked
because what it points to can't be read, it is `path:line: link: unknown: reason`: not fine, and not broken either.

Every form of output shows what is unknown. A count names it apart: it is not among the good ones, nor among the broken ones.

## Options rejected

- **Skip it with a warning on stderr.** Nobody reads that in a job that is green.
- **Guess the encoding.** A wrong guess gives wrong results without a sign of it.

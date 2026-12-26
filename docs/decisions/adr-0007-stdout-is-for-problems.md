---
status: accepted
---

# ADR-0007: stdout is for the problems, stderr for everything else

## Context

People pipe the output into other tools: `mdlinks docs | wc -l` counts the problems, and an editor reads each line as a place to jump to.

## Decision

stdout holds the problems and nothing else: one line for each, or the machine-readable form if that was asked for. Without problems, the plain form
prints nothing there. Whatever else mdlinks has to say to a person goes to stderr. No colours in either.

## Options rejected

- **A closing line on stdout, as many checkers have.** Each tool that reads the output would have to know that line and leave it out.

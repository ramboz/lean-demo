---
status: accepted
---

# ADR-0006: Python 3.9 and its standard library, nothing else

## Context

mdlinks runs in other people's CI jobs and pre-commit hooks, often on the Python that the system came with.

## Decision

The package needs Python 3.9 or newer and imports nothing but its standard library. pytest and ruff are for working on it only.

## Options rejected

- **A Markdown parser such as markdown-it-py.** It would read rare cases better, but has to be installed and kept up to date wherever mdlinks runs. mdlinks
  reads the few forms that matter by itself, and a missed rare case is a bug to fix.

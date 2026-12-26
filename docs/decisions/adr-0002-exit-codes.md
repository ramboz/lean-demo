---
status: accepted
---

# ADR-0002: Exit code 1 means broken links, and 2 that something wasn't checked

## Context

CI jobs and scripts act on the exit code alone. "Some links are broken" and "I couldn't look" need different answers: the first is for the author, the
second for whoever set up the job.

## Decision

- 0: everything was checked, and no link is broken.
- 1: everything was checked, and at least one link is broken.
- 2: something wasn't checked. This wins over 1. Wrong options, a folder that isn't there, and a folder without any Markdown file are a 2 as well.

This holds for every option and every form of output.

## Options rejected

- **1 for everything that isn't fine.** A wrong path in a CI job would look like a broken link.
- **0 for a folder without Markdown files.** It is nearly always the wrong folder, and the job would stay green for ever.

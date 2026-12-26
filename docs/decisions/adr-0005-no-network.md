---
status: accepted
---

# ADR-0005: mdlinks never uses the network

## Context

Checking web links is slow, fails for reasons that have nothing to do with the author, and tells other servers what somebody is writing.

## Decision

mdlinks opens no connection. A link with a scheme (`https:`, `mailto:`) or one that starts with `//` is left alone: it is neither checked nor counted
nor reported.

## Options rejected

- **An option for web links.** There are good tools for it, and one of them can run beside mdlinks.

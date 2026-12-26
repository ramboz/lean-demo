---
status: accepted
---

# ADR-0009: mdlinks reads line by line, and leaves three rare forms out

## Context

mdlinks has no Markdown parser (ADR-0006). What a line means can depend on the lists and quotes around it, and each such case that is added has broken
another one. Without a stated limit, no slice about Markdown is ever finished.

## Decision

- **Code** is what stands between backticks, or between fences, also where the fence opens in a list item or in a quote. Code that is only indented is
  not recognised: mdlinks reads its lines as text, and may report a link in them. Whoever wants it left alone puts fences around it.
- **A line that gives a target**, `[guide]: guide.md`, counts if it starts with at most three spaces. One that is indented more, or stands in a quote, is
  not looked at, so a broken target there is missed.
- **A title** after a target holds no quote mark of its own kind, also not with a backslash before it. A line with such a title is not looked at.

These three are on purpose, and no bugs. For all other rare cases ADR-0006 counts: one that is missed is a bug to fix.

## Options rejected

- **Follow the lists and quotes for every line.** That is most of a parser, for forms that hardly anyone writes.
- **Leave out whatever is indented by four spaces.** Text in a list item is often indented that much, and its links would go unchecked.

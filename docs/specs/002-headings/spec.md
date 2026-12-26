---
status: ready
---

# Spec 002: Links to headings

## Why

Many links point to a heading: `[Install](guide.md#install)`. When somebody renames the heading, the link still opens the right file, but at its top. mdlinks
doesn't notice, as it leaves out what comes after `#`.

## What is in

Links to headings in the same file and in other Markdown files, with the anchors that GitHub makes for them.

## What is not

The anchors of other sites, such as GitLab's. Lines of source code, as in `tool.py#L10`.

## Slices

| Slice | What | Needs |
|---|---|---|
| 002-01 | [Links to headings are checked](slice-01-headings.md) |  |
| 002-02 | [Repeated headings, underlined headings and anchors by hand](slice-02-more-anchors.md) | 002-01 |

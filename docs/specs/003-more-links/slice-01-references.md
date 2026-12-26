---
status: done
tests: acceptance/test_003_01.py
---

# 003-01: Links with the target elsewhere in the file

Markdown can keep a target apart from the text: `[the guide][guide]` in a sentence, and `[guide]: guide.md` on a line of its own.
Which rare forms are left out on purpose: [ADR-0009](../../decisions/adr-0009-what-of-markdown-is-read.md).

## Acceptance Criteria

1. The target of a line `[guide]: guide.md` is checked as any other link, whether or not something uses it, and wherever in the file it stands. If it is broken,
   the line reported is that one, once: `index.md:9: guide.md: no such file`.
2. Such a line may start with up to three spaces, have its target in `<…>`, and a title after it: `[guide]: <my guide.md> "The guide"`.
3. `[the guide][nope]` and `[nope][]`, without a line `[nope]: …` in the same file, are broken: `index.md:3: [nope]: no such reference`, once for each use. So is
   an image `![plan][nope]`.
4. Names are the same if they differ only in letter case or in the amount of space between words: `[x][The  Guide]` finds `[the guide]: guide.md`.
5. `[nope]` alone is ordinary text and never reported. So are footnotes: `[^1]`, `[text][^1]` and `[^1]: See there`.
6. In code, nothing of this is looked at: `` `a[0][1]` `` and what stands between fences.

## Notes

- A line that ADR-0009 leaves out (quoted, indented by four or more, or with its own quote mark in the title) gives no name either, so a use of
  that name is reported as `no such reference`. The ADR speaks only of the missed target. If uses should stay quiet, that needs the owner's word.
- Uses, inline links and code between backticks are looked for in a paragraph as a whole, so each may run onto more lines. The line reported is
  the one where the text in the first brackets ends, and a name over two lines is shown on one. `blocks` in `links.py` says where a paragraph ends.
- In a line that gives a target, the name may run onto the next line too, and the target may stand on the line after `[name]:`.
- `headings.py` still drops the `[ref]` of `[text][ref]` from an anchor, also when no line gives `ref` a target.
- A target line may start a list item. An item nested so deep that its line starts with four or more spaces is indented more than ADR-0009 reads.
- A title over several lines ends the search at a blank line, a fence, or a line that starts a heading, quote or list item.
- `[a][name](x.md)` is the link `[name](x.md)` after plain `[a]` if no line gives `name`, and a use of `name` if one does.

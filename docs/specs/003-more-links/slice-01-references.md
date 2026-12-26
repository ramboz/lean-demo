---
status: done
tests: acceptance/test_003_01.py
---

# 003-01: Links with the target elsewhere in the file

Markdown can keep a target apart from the text: `[the guide][guide]` in a sentence, and `[guide]: guide.md` on a line of its own.

## Acceptance Criteria

1. The target of a line `[guide]: guide.md` is checked as any other link, whether or not something uses it, and wherever in the file it stands. If it is broken,
   the line reported is that one, once: `index.md:9: guide.md: no such file`.
2. Such a line may start with up to three spaces, have its target in `<…>`, and a title after it: `[guide]: <my guide.md> "The guide"`.
3. `[the guide][nope]` and `[nope][]`, without a line `[nope]: …` in the same file, are broken: `index.md:3: [nope]: no such reference`, once for each use. So is
   an image `![plan][nope]`.
4. Names are the same if they differ only in letter case or in the amount of space between words: `[x][The  Guide]` finds `[the guide]: guide.md`.
5. `[nope]` alone is ordinary text and never reported. So are footnotes: `[^1]`, `[text][^1]` and `[^1]: See there`.
6. In code, nothing of this is looked at: `` `a[0][1]` `` and what stands between fences.

Which rare forms are left out on purpose: [ADR-0009](../../decisions/adr-0009-what-of-markdown-is-read.md).

## Notes

- `find` in `mdlinks/links.py` also gives the targets on lines of their own, and a `Missing` for each name without one. Whoever corrects links (003-02)
  has to change such a line too, and leave a `Missing` alone.
- Names are looked for in whole paragraphs, since a name or code may go over two lines. Links with `(…)` are still read line by line.
- What stands in an HTML comment is looked at, as for other links.
- A line that gives a target may also be the first of a list item, `- [guide]: guide.md`: ADR-0009 doesn't leave that out. `item_text` finds where it
  starts. With four or more spaces before the marker, or with a quote around it, it is left out as any other.

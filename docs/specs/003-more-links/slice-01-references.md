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

- `find` in `mdlinks/links.py` gives the targets of `[name]: …` lines along with the other links, and a name without a target as a `NoReference`.
  Slice 003-02, which corrects links, has to tell that one apart.
- The lines that ADR-0009 leaves out (indented, quoted, a title with its own quote mark) still make their name known, so that uses of it aren't
  reported. Their targets aren't checked.
- A target may stand on the line after `[name]:`. The line reported is then the target's.
- Code may be wrapped over lines. It ends at a blank line (also a quoted one), a list item, a table row and where a quote starts. Inline links follow
  the same rule as references.
- A wrapped use is reported on the line where its first pair of brackets closes.
- Nobody has reviewed the corrections that followed the refused try.

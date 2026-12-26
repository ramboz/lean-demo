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

## Notes

- `links.targets` yields what has to be followed, with the lines `[name]: target`; `links.references` yields the names without such a line. Each gives
  the place in the line, to sort by.
- Any line that starts with `[name]:` counts as giving the name, also indented (outside a block of code) or with its target on the next line. Only a whole line with a target is
  checked, so a target on the next line isn't.
- Indented blocks of code are left out of `references` only. `links.targets` still follows `[x](y.md)` in them, as it did before this slice, although
  the README says that what stands in code isn't a link. That is a bug for `fix`.
- Another one, also from before: `[a](gone.md "say \"hi\"")`, an inline link with an escaped quote in its title, isn't checked. Only the lines
  `[name]: target` handle it.
- Code blocks are found line by line, without a full Markdown parser. Code that starts on the line of a list marker, five spaces after it, isn't seen.

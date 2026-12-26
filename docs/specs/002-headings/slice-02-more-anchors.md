---
status: done
tests: acceptance/test_002_02.py
needs: 002-01
---

# 002-02: Repeated headings, underlined headings and anchors by hand

The rest of what gives an anchor on GitHub. Without it, right links are reported as broken.

## Acceptance Criteria

1. A heading whose anchor is taken gets a number: three headings `## Usage` have the anchors `usage`, `usage-1` and `usage-2`. `#usage-3` is broken.
2. The number goes up until the anchor is free. `## Usage`, `## Usage 1`, `## Usage` have `usage`, `usage-1` and `usage-2`. `## Usage`, `## Usage`,
   `## Usage 1` have `usage`, `usage-1` and `usage-1-1`.
3. A line of text with a line of only `=` or only `-` below it is a heading too, and is counted with the others in the order of the file. The text doesn't
   start a list, a quote or a `#` heading, and before it is nothing, an empty line, another heading, a line of only `=` or only `-`, or a block of code
   between fences. After an empty line, `---` is a rule and makes no heading.
   Only one line of text counts. Markdown also makes a heading of two or more lines with a line of `=` or `-` below them. That one isn't looked for,
   on purpose, and none of its lines gives an anchor: with the lines `One`, `Two` and `---`, `#two` and `#one-two` are both broken.
4. A block at the very top of the file between two lines `---` holds settings, not text: with `title: Guide` in it, `#title-guide` is broken.
5. `<a id="old-name"></a>` and `<a name="old-name">` give the anchor `old-name`, in the letter case that is written there. In code they give none.

## Notes

- `headings()` in `mdlinks/links.py` gives the headings in their order, and `anchors()` numbers them. Anchors by hand don't count for the numbers.
- `without_fences()` keeps track of the list items and quotes that a line is in, as only they tell what a fence belongs to. A block ends with its
  item or quote. This holds for `find()` too, so links in such code are no longer reported. A fence that is indented by four or more within what
  it is in is only indented code, so it is read as text (ADR-0009).
- The settings at the top give no anchors, but links in them are still followed, as before: a file may just start with a rule, and then its links
  would go unchecked.
- A comment that starts a line goes on to its `-->`, also over empty lines, and nothing in it gives an anchor. `paragraphs()` puts the lines together
  that an `<a>` tag, code between backticks or a comment within a text may go over.
- `find()` still follows links in comments, as before this slice, and a fence that is opened in a comment counts there.

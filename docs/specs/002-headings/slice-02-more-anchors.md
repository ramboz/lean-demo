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

- Not handled, as no criterion asks for it: an `<a>` tag over two lines gives no anchor, and one inside an HTML comment over several lines still gives one.
- A line that is indented as part of a list item, after an empty line, counts as a line of text. With `---` at the start of the next line it is taken for
  a heading, which GitHub reads as a rule.

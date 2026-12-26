"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# The markers of the list items that start on a line, such as `- ` or `1. - `.
ITEM = re.compile(r"(?: *(?:[-+*]|\d{1,9}[.)]) {1,4}(?! ))+")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")

IMAGE = re.compile(r"!\[[^\[\]]*" + INLINE.pattern)
HEADING = re.compile(r" {0,3}#{1,6} (.*)")
# The line below an underlined heading.
UNDERLINE = re.compile(r" {0,3}(?:=+|-+)[ \t]*$")
# What is no text to underline: indented code, a list, a quote, a `#` heading, a rule or a line that gives a target.
NO_TEXT = re.compile(r"    | {0,3}(?:(?:[-+*]|\d{1,9}[.)]|#{1,6})(?:\s|$)|>|([-_*])(?:[ \t]*\1){2,}[ \t]*$|\[[^\[\]]+\]:)")
# One attribute of a tag, with its value, and an `<a>` tag with its attributes.
ATTRIBUTE = re.compile(r"""\s+([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
A_TAG = re.compile(r"(?<!\\)<a((?:%s)*)\s*/?>" % ATTRIBUTE.pattern, re.I)
DEFINITION = re.compile(r" {0,3}\[([^\[\]]+)\]:")
# What is shown as it stands: a character after a backslash, code, and an address in angle brackets.
LITERAL = re.compile(r"\\([!-/:-@\[-`{-~])|(?<!`)(`+)(?!`)(.+?)(?<!`)\2(?!`)|<([a-z][a-z0-9+.-]+:[^\s<>]*)>", re.I)
TAG = re.compile(r"<!--.*?-->|</?[a-z][a-z0-9-]*(?:\s[^<>]*)?/?>", re.I)
ENTITY = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);", re.I)
# A pair of underscores that stands for emphasis, which those inside a word don't.
EMPHASIS = re.compile(r"(?<!\w)(_+)(?=[^\s_])(.+?)(?<=[^\s_])\1(?!\w)")


def without_fences(text: str) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences."""
    fence = ""
    column = 0  # where the text of the list item starts that the fence was opened on, or 0
    for number, line in enumerate(text.split("\n"), 1):
        wide = line.expandtabs(4)
        # A block in a list item ends with the item, also if it has no closing fence.
        if fence and wide.strip() and wide[:column].strip(" "):
            fence = ""
        if fence:
            mark = FENCE.match(wide[column:])
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
            continue
        item = ITEM.match(wide)
        column = item.end() if item else 0
        mark = FENCE.match(wide[column:])
        if mark and not (mark[1][0] == "`" and "`" in mark[2]):
            fence = mark[1]
        else:
            yield number, line


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written."""
    for number, line in without_fences(text):
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            yield number, link[1] if link[1] is not None else link[2]


def anchor(heading: str, labels: set[str]) -> str:
    """The anchor that GitHub makes for the text of a heading. `labels` are those of the links that are defined."""
    literals: list[str] = []

    def keep(text: str) -> str:
        literals.append(text)
        return f"\0{len(literals) - 1}\0"

    def literal(m: re.Match[str]) -> str:
        code = m[3]
        if code is None:
            return keep(m[1] or m[4])
        return keep(code[1:-1] if code[0] == code[-1] == " " and code.strip() else code)

    text = LITERAL.sub(literal, heading.replace("\0", ""))
    text = INLINE.sub("]", IMAGE.sub("", text))
    text = re.sub(r"\]\[([^\[\]]+)\]", lambda m: "]" if m[1].lower() in labels else m[0], text)
    text = ENTITY.sub(lambda m: keep(html.unescape(m[0])), TAG.sub("", text))
    found = 1
    while found:  # one pair may stand inside another
        text, found = EMPHASIS.subn(r"\2", text)
    text = re.sub("\0(\\d+)\0", lambda m: literals[int(m[1])], text).lower()
    # Letters with their marks, digits, `-`, `_` and spaces.
    kept = (c for c in text if c in " -_" or unicodedata.category(c)[0] in "LM" or unicodedata.category(c) == "Nd")
    return "".join(kept).replace(" ", "-")


def without_settings(text: str) -> str:
    """The text with empty lines in place of a block of settings at its top, between two lines `---`."""
    lines = text.split("\n")
    if lines[0].rstrip() == "---":
        for end in range(1, len(lines)):
            if lines[end].rstrip() == "---":
                lines[: end + 1] = [""] * (end + 1)
                break
    return "\n".join(lines)


def headings(lines: list[tuple[int, str]]) -> Iterator[str]:
    """The texts of the headings, in their order. `lines` are those outside fences, with their numbers."""
    for i, (number, line) in enumerate(lines):
        mark = HEADING.match(line)
        if mark:
            # A heading may end in a row of `#`, which isn't part of its text.
            yield re.sub(r"(?:^|[ \t])#+$", "", mark[1].strip()).strip()
            continue
        if not line.strip() or UNDERLINE.match(line) or NO_TEXT.match(line.expandtabs(4)):
            continue
        below = lines[i + 1] if i + 1 < len(lines) else (0, "")
        if below[0] != number + 1 or not UNDERLINE.match(below[1]):
            continue
        # A line of text above would belong to the heading. A gap in the numbers is a block between fences.
        before = lines[i - 1] if i else (0, "")
        if before[0] != number - 1 or not before[1].strip() or HEADING.match(before[1]) or UNDERLINE.match(before[1]):
            yield line.strip()


def by_hand(line: str) -> Iterator[str]:
    """The anchors that are written as `<a id="…">` or `<a name="…">` in a line."""
    shown = re.sub(r"<!--.*?-->", "", CODE.sub(" ", line))
    for tag in A_TAG.finditer(shown):
        for name, *values in ATTRIBUTE.findall(tag[1]):
            if name.lower() in ("id", "name"):
                yield html.unescape("".join(values))


def anchors(text: str) -> set[str]:
    """The anchors of a text: those of its headings, and those written by hand."""
    lines = list(without_fences(without_settings(text)))
    labels = {m[1].lower() for m in (DEFINITION.match(line) for _, line in lines) if m}
    taken: dict[str, int] = {}  # the anchors of the headings, each with the last number tried for it
    for heading in headings(lines):
        first = found = anchor(heading, labels)
        while found in taken:
            taken[first] += 1
            found = f"{first}-{taken[first]}"
        taken[found] = 0
    return set(taken).union(*(by_hand(line) for _, line in lines))

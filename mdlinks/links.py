"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterator
from typing import Optional

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# What a list item or a quote starts with.
ITEM = re.compile(r" *(?:[-+*]|\d{1,9}[.)]) {1,4}(?! )")
QUOTE = re.compile(r" *> ?")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")

IMAGE = re.compile(r"!\[[^\[\]]*" + INLINE.pattern)
HEADING = re.compile(r" {0,3}#{1,6} (.*)")
UNDERLINE = re.compile(r"\s*(?:=+|-+)\s*")
# The start of a list, a quote or a `#` heading, or a whole line that is a rule: no text for an underlined heading.
NO_TEXT = re.compile(r"\s*(?:>|(?:[-+*]|\d{1,9}[.)]|#{1,6})(?:\s|$)|(?:[*_]\s*){3,}$)")
SETTINGS = re.compile(r"---[ \t]*\n(?:.*\n)*?---[ \t]*(?:\n|\Z)")
DEFINITION = re.compile(r" {0,3}\[([^\[\]]+)\]:")
# What is shown as it stands: a character after a backslash, code, and an address in angle brackets.
LITERAL = re.compile(r"\\([!-/:-@\[-`{-~])|(?<!`)(`+)(?!`)(.+?)(?<!`)\2(?!`)|<([a-z][a-z0-9+.-]+:[^\s<>]*)>", re.I)
TAG = re.compile(r"<!--.*?-->|</?[a-z][a-z0-9-]*(?:\s[^<>]*)?/?>", re.I)
ENTITY = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);", re.I)
# A pair of underscores that stands for emphasis, which those inside a word don't.
EMPHASIS = re.compile(r"(?<!\w)(_+)(?=[^\s_])(.+?)(?<=[^\s_])\1(?!\w)")

# An attribute of a tag, with its value in the second, third or fourth group.
ATTRIBUTE = re.compile(r"""\s+([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
# An <a> tag, with its attributes in the last group. What hides one comes first: a backslash, code or a comment.
A_TAG = re.compile(
    r"\\[!-/:-@\[-`{-~]|(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)|<!--.*?-->"
    r"""|<a((?:\s+[^\s"'<>/=]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)+)\s*/?>""", re.I)


def opened(line: str) -> tuple[list[int], str]:
    """The list items and quotes that a line starts, or is deep in, and the rest of the line.

    A list item is the width that its lines are indented by, and a quote is 0."""
    around = []
    while True:
        quote = QUOTE.match(line)
        start = quote or ITEM.match(line)
        if not start:
            break
        around.append(0 if quote else start.end())
        line = line[start.end():]
    deep = indent(line) - 3
    if deep > 0:  # in a list item from an earlier line, whose text starts at most three spaces before this
        around.append(deep)
        line = line[deep:]
    return around, line


def inside(line: str, around: list[int]) -> Optional[str]:
    """The rest of a line that is still in these list items and quotes, or None."""
    for width in around:
        if width:
            if line[:width].strip(" "):
                return None
            line = line[width:]
        else:
            quote = QUOTE.match(line)
            if not quote:
                return None
            line = line[quote.end():]
    return line


def indent(line: str) -> int:
    wide = line.expandtabs(4)
    return len(wide) - len(wide.lstrip(" "))


def without_fences(text: str) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences."""
    fence = ""
    around: list[int] = []  # the list items and quotes that the fence was opened in
    for number, line in enumerate(text.split("\n"), 1):
        wide = line.expandtabs(4)
        if fence:
            rest = inside(wide, around)
            if rest is not None:
                mark = FENCE.match(rest)
                if mark and mark[1].startswith(fence) and not mark[2].strip():
                    fence = ""
                continue
            fence = ""  # a block ends with what it is in, also if it has no closing fence
        around, rest = opened(wide)
        mark = FENCE.match(rest)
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


def headings(lines: list[tuple[int, str]]) -> Iterator[str]:
    """The texts of the headings in the numbered lines of a file, in their order."""
    before = ""
    last = 0  # the number of the line before, which is further away if a block of code is between them
    for (number, line), (after, below) in zip(lines, [*lines[1:], (0, "")]):
        heading = HEADING.match(line)
        if heading:
            # It may end in a row of `#`, which isn't part of its text.
            yield re.sub(r"(?:^|[ \t])#+$", "", heading[1].strip()).strip()
        elif (
            line.strip() and not UNDERLINE.fullmatch(line) and not NO_TEXT.match(line)
            and after == number + 1 and UNDERLINE.fullmatch(below) and abs(indent(below) - indent(line)) < 4
            and (number > last + 1 or not before.strip() or HEADING.match(before) or UNDERLINE.fullmatch(before))
        ):
            yield line.strip()
        before, last = line, number


def by_hand(line: str) -> Iterator[str]:
    """The anchors that the <a> tags in a line give."""
    for tag in A_TAG.finditer(line):
        for name, *values in ATTRIBUTE.findall(tag[2] or ""):
            if name.lower() in ("id", "name"):
                yield html.unescape("".join(values))


def anchors(text: str) -> set[str]:
    """The anchors in a text: those of its headings, and those written by hand."""
    settings = SETTINGS.match(text)
    lines = list(without_fences(text[settings.end():] if settings else text))
    labels = {m[1].lower() for m in (DEFINITION.match(line) for _, line in lines) if m}
    taken: dict[str, int] = {}  # each anchor of a heading, with the last number that was added to it
    for heading in headings(lines):
        name = first = anchor(heading, labels)
        while name in taken:
            taken[first] += 1
            name = f"{first}-{taken[first]}"
        taken[name] = 0
    return {*taken, *(name for _, line in lines for name in by_hand(line))}

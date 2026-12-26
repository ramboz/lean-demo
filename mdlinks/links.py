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
DEFINITION = re.compile(r" {0,3}\[([^\[\]]+)\]:")
# What stands below the text of an underlined heading, and what starts a list or a quote.
UNDERLINE = re.compile(r" {0,3}(?:=+|-+)\s*")
BLOCK = re.compile(r" {0,3}(?:>|(?:[-+*]|\d{1,9}[.)])(?:\s|$))")
BY_HAND = re.compile(r"""<a\s(?:[^<>]*\s)?(?:id|name)\s*=\s*["']([^"']*)["'][^<>]*>""", re.I)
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


def headings(text: str) -> Iterator[str]:
    """The text of each heading, in the order of the file."""
    last, fresh, seen = "", True, 0  # the only line of text so far, and whether a new one would be the first
    for number, line in without_fences(text):
        if number != seen + 1:  # a block of code was between them
            last, fresh = "", True
        seen = number
        if m := HEADING.match(line):
            # A heading may end in a row of `#`, which isn't part of its text.
            yield re.sub(r"(?:^|[ \t])#+$", "", m[1].strip()).strip()
            last, fresh = "", True
        elif not line.strip() or UNDERLINE.fullmatch(line):
            if last and line.strip():
                yield last
            last, fresh = "", True
        else:
            last = line.strip() if fresh and not BLOCK.match(line) else ""
            fresh = False


def anchors(text: str) -> set[str]:
    """What a link can name in a text: its headings, and the anchors that are written by hand."""
    lines = [line for _, line in without_fences(text)]
    labels = {m[1].lower() for m in map(DEFINITION.match, lines) if m}
    found: set[str] = set()
    times: dict[str, int] = {}
    for heading in headings(text):
        name = anchor(heading, labels)
        times[name] = times.get(name, -1) + 1
        found.add(f"{name}-{times[name]}" if times[name] else name)
    for line in lines:
        found.update(BY_HAND.findall(CODE.sub("", line)))
    return found

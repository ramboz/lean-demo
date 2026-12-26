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
UNDERLINE = re.compile(r" {0,3}(?:=+|-+)[ \t]*$")
# What can't be the text of an underlined heading: a list, a quote, a `#` heading, a rule, a definition or code.
NO_TEXT = re.compile(
    r" {0,3}(?:(?:[-+*]|\d{1,9}[.)])(?:\s|$)|>|#{1,6}(?:\s|$)|([-_*])(?:[ \t]*\1){2,}[ \t]*$|\[[^\[\]]+\]:)|\s*$| {4}| {0,3}\t")
# A line that draws a rule across the page, and the start of a line in a block quote.
RULE = re.compile(r" {0,3}([-_*])(?:[ \t]*\1){2,}[ \t]*$")
QUOTE = re.compile(r"( *)> ?")
# An attribute of an HTML tag: its name, and its value in one of three ways of writing it.
ATTRIBUTE = re.compile(r"""\s+([^\s"'=<>`/]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?""")
# A tag, and what comes before it and can hide one: a comment, an escaped character and code, which ends with its paragraph.
HIDDEN_OR_TAG = re.compile(
    r"""<!--.*?-->|\\[!-/:-@\[-`{-~]|(?<!`)(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)"""
    r"""|<([a-z][a-z0-9-]*)((?:\s+[^\s"'=<>`/]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*)\s*/?>""",
    re.I | re.S)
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
    """The text with empty lines for a block of settings between two lines `---` at its very top."""
    lines = text.split("\n")
    if lines[0].rstrip() == "---":
        for end in range(1, len(lines)):
            if lines[end].rstrip() == "---":
                return "\n".join([""] * (end + 1) + lines[end + 1:])
    return text


def headings(lines: list[tuple[int, str]]) -> Iterator[str]:
    """The text of each heading, in the order of the file. `lines` are those outside fences, with their numbers."""
    free = True  # whether an underlined heading may start on this line
    last = 0
    for index, (number, line) in enumerate(lines):
        free = free or number != last + 1  # a block of code stood before this line
        last = number
        mark = HEADING.match(line)
        if mark:
            # A heading may end in a row of `#`, which isn't part of its text.
            yield re.sub(r"(?:^|[ \t])#+$", "", mark[1].strip()).strip()
        underline = UNDERLINE.match(line)
        if free and not underline and not NO_TEXT.match(line) and index + 1 < len(lines):
            below, under = lines[index + 1]
            if below == number + 1 and UNDERLINE.match(under):
                yield line.strip()
        free = bool(mark or underline or not line.strip())


def prose(source: list[str], depth: int = 0) -> tuple[list[str], bool]:
    """The lines without blocks of code, also those in block quotes, with an empty line wherever a paragraph can't go on.

    Also tells whether an indented block of code may follow the last line.
    """
    lines = list(without_fences("\n".join(source)))
    kept: list[str] = []
    column = 0  # where the text of the last list item starts, or 0
    free = True  # whether an indented block of code may start on this line
    last = index = 0
    while index < len(lines):
        number, line = lines[index]
        index += 1
        if number != last + 1:
            kept.append("")
            free = True
            opener = source[last].expandtabs(4)  # of the fence that stood here
            if not ITEM.match(opener) and len(opener) - len(opener.lstrip(" ")) < column:
                column = 0  # the fence ended the list
        last = number
        wide = line.expandtabs(4)
        indent = len(wide) - len(wide.lstrip(" "))
        if not wide.strip():
            free = True
            kept.append("")
            continue
        if free and indent >= column + 4:
            continue
        rule = RULE.match(wide[column if indent >= column else 0:])
        item = None if rule else ITEM.match(wide)
        start = item.end() if item else indent
        base = column if start >= column else 0  # where the list item starts that this line is in, or 0
        if item:
            column = item.end()
        if wide[start:start + 1] == ">" and start - base <= 3 and depth < 50:  # deeper quotes are read as text
            if not item:
                column = base
            quoted = [wide[start + 1:].removeprefix(" ")]
            while index < len(lines) and lines[index][0] == last + 1:
                below = lines[index][1].expandtabs(4)
                mark = QUOTE.match(below)
                if not (mark and base <= len(mark[1]) <= base + 3):
                    break
                quoted.append(below[mark.end():])
                last += 1
                index += 1
            inner, free = prose(quoted, depth + 1)
            # Without an empty line after it, a paragraph in the quote goes on.
            kept += ["", *inner, ""] if free else ["", *inner]
            continue
        if not item and free:
            column = min(column, indent)
        heading = HEADING.match(wide[base:])
        # A line of `=` or `-` ends a paragraph only if it is in the same list item.
        underline = not free and indent >= column and UNDERLINE.match(wide[column:])
        if (heading or rule) and not item:
            column = base
        free = bool(heading or rule or underline)
        kept += ["", line, ""] if heading else [line]
    return kept, free or last != len(source)


def anchors_by_hand(text: str) -> Iterator[str]:
    """The `id` and `name` of each `<a>` tag that isn't in code or in a comment."""
    for tag in HIDDEN_OR_TAG.finditer(text):
        if tag[2] and tag[2].lower() == "a":
            for attribute in ATTRIBUTE.finditer(tag[3]):
                if attribute[1].lower() in ("id", "name"):
                    yield html.unescape(attribute[2] or attribute[3] or attribute[4] or "")


def anchors(text: str) -> set[str]:
    """The anchors in a text: those of its headings, and those written by hand."""
    lines = list(without_fences(without_settings(text)))
    labels = {m[1].lower() for m in (DEFINITION.match(line) for _, line in lines) if m}
    found: set[str] = set()
    numbers: dict[str, int] = {}  # the last number that was given to a repeated anchor
    for heading in headings(lines):
        first = unique = anchor(heading, labels)
        while unique in found:
            numbers[first] = numbers.get(first, 0) + 1
            unique = f"{first}-{numbers[first]}"
        found.add(unique)
    return found | set(anchors_by_hand("\n".join(prose(without_settings(text).split("\n"))[0])))

"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterator
from typing import Optional

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# The markers of the list items that start on a line, such as `- ` or `1. - `.
ITEM = re.compile(r"(?: *(?:[-+*]|\d{1,9}[.)]) {1,4}(?! ))+")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")

IMAGE = re.compile(r"!\[[^\[\]]*" + INLINE.pattern)
HEADING = re.compile(r" {0,3}#{1,6} (.*)")
# The marks of quotes and list items that may stand before a target's line.
MARKS = r"(?: {0,3}(?:>|[-+*](?= )|\d{1,9}[.)](?= )))*"
LABEL = r"\[((?:\\.|[^\[\]\\])+)\]:"
# A line that gives a name, however far it is indented: its target may be in a form that isn't read.
NAMED = re.compile(MARKS + r"\s*" + LABEL)
# A line `[name]: target`, perhaps with a title, which may go on below.
DEFINITION = re.compile(
    MARKS + r" {0,3}" + LABEL + r"[ \t]*(?:<([^<>]*)>|([^\s<]\S*))"
    r"""(?:[ \t]+(?:"[^"]*(?:"|$)|'[^']*(?:'|$)|\([^()]*(?:\)|$)))?\s*$""")
QUOTE = re.compile(r"(?: {0,3}> ?)*")
# `[text][name]` or `[text][]`. The text may hold brackets in brackets.
REFERENCE = re.compile(r"\[((?:[^\[\]]|\[(?:[^\[\]]|\[[^\[\]]*\])*\])*)\]\[([^\[\]]*)\]")
# Where brackets are not those of a link: after a backslash, in code, in an address.
HIDDEN = re.compile(r"\\[\\`\[\]]|(?<!`)(`+)(?!`)(?s:.+?)(?<!`)\1(?!`)|<[a-z][a-z0-9+.-]+:[^\s<>]*>", re.I)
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


def name(label: str) -> str:
    """A name as it is compared: letter case and the amount of space don't matter."""
    return " ".join(label.split()).casefold()


def names(lines: list[str]) -> set[str]:
    """The names that have a line with a target."""
    return {name(m[1]) for m in map(NAMED.match, lines) if m and not m[1].startswith("^")}


def definition(line: str) -> Optional[re.Match[str]]:
    """The line as one with a target, or None. A footnote is none."""
    m = DEFINITION.match(line)
    return m if m and not m[1].startswith("^") else None


def targets(text: str) -> Iterator[tuple[int, int, str]]:
    """The targets of links and images: the number of the line, the place in it, and the target as it is written."""
    for number, line in without_fences(text):
        defined = definition(line)
        if defined:
            yield number, 0, defined[2] if defined[2] is not None else defined[3]
            continue
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            yield number, link.start(), link[1] if link[1] is not None else link[2]


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written."""
    for number, _, link in targets(text):
        yield number, link


def blocks(text: str) -> Iterator[list[tuple[int, int, str]]]:
    """The runs of lines that a link may be spread over. Of each line: number, width of the quote marks, the rest."""
    block: list[tuple[int, int, str]] = []
    for number, line in without_fences(text):
        start = QUOTE.match(line).end()
        rest = line[start:]
        # A line with a target holds no links, but other text after `[name]:` may.
        alone = not rest.strip() or definition(line) is not None
        heading = HEADING.match(rest) is not None
        if block and (alone or heading or ITEM.match(rest) or number != block[-1][0] + 1):
            yield block
            block = []
        if heading:
            yield [(number, start, rest)]
        elif not alone:
            block.append((number, start, rest))
    if block:
        yield block


def uses(shown: str, start: int = 0, end: Optional[int] = None) -> Iterator[re.Match[str]]:
    """The `[text][name]` in a text, also those in the text of another."""
    for use in REFERENCE.finditer(shown, start, len(shown) if end is None else end):
        yield from uses(shown, *use.span(1))
        yield use


def references(text: str) -> Iterator[tuple[int, int, str]]:
    """The names that are used without a line with a target: line, place in it, and the name as it is written."""
    defined = names([line for _, line in without_fences(text)])
    for block in blocks(text):
        joined = "\n".join(line for _, _, line in block)
        # Both keep every character in its place.
        shown = HIDDEN.sub(lambda m: re.sub(r"[^\n]", "x", m[0]), joined)
        shown = INLINE.sub(lambda m: "]" + re.sub(r"[^\n]", " ", m[0][1:]), shown)
        for use in uses(shown):
            group = 2 if use[2] else 1
            label = joined[use.start(group):use.end(group)]
            footnote = use[1].startswith("^") or label.startswith("^")
            # In `[a][b](c.md)` without a target for `b`, it is `[b](c.md)` that is the link.
            inline = INLINE.match(joined, use.end() - 1)
            if footnote or inline or not name(label) or name(label) in defined:
                continue
            before = joined[:use.end(1)]
            index = before.count("\n")
            number, start, _ = block[index]
            column = start + len(before) - before.rfind("\n") - 1
            yield number, column, " ".join(label.split()) if "\n" in label else label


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
    text = re.sub(r"\]\[([^\[\]]+)\]", lambda m: "]" if name(m[1]) in labels else m[0], text)
    text = ENTITY.sub(lambda m: keep(html.unescape(m[0])), TAG.sub("", text))
    found = 1
    while found:  # one pair may stand inside another
        text, found = EMPHASIS.subn(r"\2", text)
    text = re.sub("\0(\\d+)\0", lambda m: literals[int(m[1])], text).lower()
    # Letters with their marks, digits, `-`, `_` and spaces.
    kept = (c for c in text if c in " -_" or unicodedata.category(c)[0] in "LM" or unicodedata.category(c) == "Nd")
    return "".join(kept).replace(" ", "-")


def anchors(text: str) -> set[str]:
    """The anchors of the headings in a text."""
    lines = [line for _, line in without_fences(text)]
    labels = names(lines)
    headings = (m[1].strip() for m in map(HEADING.match, lines) if m)
    # A heading may end in a row of `#`, which isn't part of its text.
    return {anchor(re.sub(r"(?:^|[ \t])#+$", "", h).strip(), labels) for h in headings}

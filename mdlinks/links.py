"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# The marker of a quote, and that of a list item with the spaces after it.
QUOTE = re.compile(r" {0,3}> ?")
ITEM = re.compile(r" {0,3}(?:[-+*]|\d{1,9}[.)])(?: {1,4}(?! )| (?= )|$)")
RULE = re.compile(r" {0,3}([-_*])(?: *\1){2,} *$")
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
# Code between backticks, which may go on in the next line of its paragraph.
SPAN = re.compile(r"(?<![`\\])(`+)(?!`)(?:(?!\n[ \t]*\n).)+?(?<!`)\1(?!`)", re.S)
# Code, which is kept, or an HTML comment. One that starts a line may go over empty lines, and needs no end.
COMMENT = re.compile(
    r"(%s)|^(?:[ >]|[-+*] |\d{1,9}[.)] )*<!--(?:-?>|.*?(?:-->|\Z))|(?<!\\)<!--(?:-?>|(?:(?!\n[ \t]*\n).)*?-->)"
    % SPAN.pattern.replace("\\1", "\\2"), re.M | re.S)
# Where a paragraph ends: before an empty line, a heading, a list item or a row of a table.
BLOCKS = re.compile(r"\n(?=[ \t]*$| {0,3}(?:#|[-+*] |\d{1,9}[.)] |\|))", re.M)
QUOTED = re.compile(r"^(?: {0,3}>)+", re.M)
DEFINITION = re.compile(r" {0,3}\[([^\[\]]+)\]:")
# What is shown as it stands: a character after a backslash, code, and an address in angle brackets.
LITERAL = re.compile(r"\\([!-/:-@\[-`{-~])|(?<!`)(`+)(?!`)(.+?)(?<!`)\2(?!`)|<([a-z][a-z0-9+.-]+:[^\s<>]*)>", re.I)
TAG = re.compile(r"<!--.*?-->|</?[a-z][a-z0-9-]*(?:\s[^<>]*)?/?>", re.I)
ENTITY = re.compile(r"&(?:#\d+|#x[0-9a-f]+|[a-z][a-z0-9]*);", re.I)
# A pair of underscores that stands for emphasis, which those inside a word don't.
EMPHASIS = re.compile(r"(?<!\w)(_+)(?=[^\s_])(.+?)(?<=[^\s_])\1(?!\w)")


def without_fences(text: str, indents: dict[int, int] | None = None) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences.

    `indents` gets, for each line in list items and no quote, the number of spaces that they indent it by.
    """
    fence = ""
    inside: list[int] = []  # the quotes, as 0, and list items, as the width of their indentation, that are open
    paragraph = comment = False
    for number, line in enumerate(text.split("\n"), 1):
        rest = line.expandtabs(4)
        kept = 0  # how many of those go on in this line
        for width in inside:
            quote = QUOTE.match(rest)
            if width == 0 and quote:
                rest = rest[quote.end():]
            elif width and (not rest.strip() or not rest[:width].strip(" ")):
                rest = rest[width:]
            else:
                break
            kept += 1
        # A block in a quote or a list item ends with it, also if it has no closing fence.
        if fence and kept == len(inside):
            mark = FENCE.match(rest)
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
            continue
        fence = ""
        if comment and kept == len(inside):
            comment = "-->" not in rest
            yield number, line
            continue
        opened = []
        while not RULE.match(rest):
            quote = QUOTE.match(rest)
            mark = quote or ITEM.match(rest)
            if not mark:
                break
            rest = rest[mark.end():]
            # An item with nothing on its first line is indented by one space more than its marker.
            opened.append(0 if quote else mark.end() if rest.strip() else len(mark[0].rstrip()) + 1)
        mark = FENCE.match(rest)
        if mark and mark[1][0] == "`" and "`" in mark[2]:
            mark = None
        block = mark or HEADING.match(rest) or RULE.match(rest)
        # A line of a paragraph that is indented less than its quote or item leaves that open.
        if not (paragraph and kept < len(inside) and not opened and not block and rest.strip()):
            inside = inside[:kept] + opened
        if indents is not None and 0 not in inside and kept == len(inside) - len(opened):
            indents[number] = sum(inside)
        comment = bool(re.match(r" {0,3}<!--(?!-?>)", rest)) and "-->" not in rest
        paragraph = bool(rest.strip()) and not block and (paragraph or not rest.startswith("    "))
        if mark:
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


def headings(lines: list[tuple[int, str]], indents: dict[int, int]) -> Iterator[str]:
    """The texts of the headings, in their order. `lines` are those outside fences, with their numbers."""
    for i, (number, line) in enumerate(lines):
        mark = HEADING.match(line)
        if mark:
            # A heading may end in a row of `#`, which isn't part of its text.
            yield re.sub(r"(?:^|[ \t])#+$", "", mark[1].strip()).strip()
            continue
        indent = indents.get(number, 0)
        rest = line.expandtabs(4)[indent:]
        if not line.strip() or UNDERLINE.match(rest) or NO_TEXT.match(rest):
            continue
        below = lines[i + 1] if i + 1 < len(lines) else (0, "")
        # The line below is in the same list items, or it is a rule or more text.
        if below[0] != number + 1 or indents.get(below[0], 0) != indent or not UNDERLINE.match(below[1].expandtabs(4)[indent:]):
            continue
        # A line of text above would belong to the heading. A gap in the numbers is a block between fences.
        before = lines[i - 1] if i else (0, "")
        if before[0] != number - 1 or not before[1].strip() or HEADING.match(before[1]) or UNDERLINE.match(before[1]):
            yield line.strip()


def without_comments(text: str) -> str:
    """The text without its HTML comments, with as many lines as before."""
    return COMMENT.sub(lambda m: m[0] if m[1] else "\n" * m[0].count("\n"), text)


def by_hand(text: str) -> Iterator[str]:
    """The anchors that are written as `<a id="…">` or `<a name="…">`. A tag may go over several lines, but not out of its block."""
    for block in BLOCKS.split(text):
        # In a quote, the markers at the start of the lines are not part of a tag.
        if block.lstrip().startswith(">"):
            block = QUOTED.sub("", block)
        for tag in A_TAG.finditer(SPAN.sub(" ", block)):
            for name, *values in ATTRIBUTE.findall(tag[1]):
                if name.lower() in ("id", "name"):
                    yield html.unescape("".join(values))


def anchors(text: str) -> set[str]:
    """The anchors of a text: those of its headings, and those written by hand."""
    text = without_settings(text)
    indents: dict[int, int] = {}
    numbered = list(without_fences(text, indents))
    # Empty lines stand for the fenced code, so that nothing reaches over it.
    whole = [""] * len(text.split("\n"))
    for number, line in numbered:
        whole[number - 1] = line
    shown = without_comments("\n".join(whole))
    left = shown.split("\n")
    lines = [(number, left[number - 1]) for number, _ in numbered]
    labels = {m[1].lower() for m in (DEFINITION.match(line) for _, line in lines) if m}
    taken: dict[str, int] = {}  # the anchors of the headings, each with the last number tried for it
    for heading in headings(lines, indents):
        first = found = anchor(heading, labels)
        while found in taken:
            taken[first] += 1
            found = f"{first}-{taken[first]}"
        taken[found] = 0
    return set(taken).union(by_hand(shown))

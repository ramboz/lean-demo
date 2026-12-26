"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# What a list item or a quote starts with. An item without text on its line, or with code that is indented, is one wider than this.
ITEM = re.compile(r" {0,3}(?:[-+*]|\d{1,9}[.)])(?:( {1,4})(?=[^ ])|(?= |$))")
QUOTE = re.compile(r" {0,3}> ?")
QUOTES = re.compile(r"^(?:\s*>)+ ?")
RULE = re.compile(r" {0,3}([-*_])(?: *\1){2,} *$")
COMMENT = re.compile(r" {0,3}<!--")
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
    r"\\[!-/:-@\[-`{-~]|(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)|<!--(?:-?>|.*?-->)"
    r"""|<a((?:\s+[^\s"'<>/=]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)+)\s*/?>""", re.I | re.S)


def opened(line: str) -> tuple[list[int], str]:
    """The list items and quotes that a line starts, and the rest of the line.

    A list item is the width that its lines are indented by, and a quote is 0."""
    around = []
    while not RULE.match(line):
        quote = QUOTE.match(line)
        item = ITEM.match(line)
        if quote:
            around.append(0)
            line = line[quote.end():]
        elif item:
            around.append(item.end() if item[1] else item.end() + 1)
            line = line[around[-1]:]
        else:
            break
    return around, line


def inside(line: str, around: list[int]) -> tuple[int, str]:
    """How many of these list items and quotes a line is still in, and the rest of the line."""
    for depth, width in enumerate(around):
        quote = QUOTE.match(line)
        if line[:width].strip(" ") if width else not quote:
            return depth, line
        line = line[width or quote.end():]
    return len(around), line


def indent(line: str) -> int:
    wide = line.expandtabs(4)
    return len(wide) - len(wide.lstrip(" "))


def without_fences(text: str, comments: bool = True) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences.

    Without `comments`, a comment that starts a line and goes over several is left out too, up to its `-->`."""
    fence = ""
    comment = False
    around: list[int] = []  # the list items and quotes that the line before is in
    prose = False  # whether the line before is text that may go on, also with less indentation
    for number, line in enumerate(text.split("\n"), 1):
        depth, rest = inside(line.expandtabs(4), around)
        if depth < len(around):  # a block ends with what it is in, also if it isn't closed
            fence, comment = "", False
        if fence:
            mark = FENCE.match(rest)
            if mark and mark[1].startswith(fence) and not mark[2].strip():
                fence = ""
            continue
        if comment:
            if "-->" in line:
                comment = False
                yield number, line[line.index("-->"):]
            continue
        starts: list[int] = []
        if not (prose and depth == len(around) and UNDERLINE.fullmatch(rest)):
            starts, rest = opened(rest)
        mark = FENCE.match(rest)
        if mark and mark[1][0] == "`" and "`" in mark[2]:
            mark = None
        block = mark or COMMENT.match(rest) or HEADING.match(rest) or RULE.match(rest)
        if starts or block or not prose or not rest.strip():
            around = around[:depth] + starts
            prose = bool(rest.strip()) and not block and indent(rest) < 4
        elif UNDERLINE.fullmatch(rest):
            prose = False
        if mark:
            fence = mark[1]
        elif not comments and COMMENT.match(rest) and "-->" not in rest:
            comment = True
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


def paragraphs(lines: list[tuple[int, str]]) -> Iterator[str]:
    """The numbered lines of a file, with those together that a tag, a comment or code may go over."""
    together: list[str] = []
    last = 0
    ended = quoted = False
    for number, line in lines:
        text = QUOTES.sub("", line)
        in_quote = text != line
        if ended or number > last + 1 or NO_TEXT.match(text) or UNDERLINE.fullmatch(text) or (in_quote and not quoted):
            yield "\n".join(together)
            together = []
        together.append(text)
        ended = not text.strip() or bool(HEADING.match(text) or UNDERLINE.fullmatch(text))
        last, quoted = number, in_quote
    yield "\n".join(together)


def by_hand(text: str) -> Iterator[str]:
    """The anchors that the <a> tags in a text give."""
    for tag in A_TAG.finditer(text):
        for name, *values in ATTRIBUTE.findall(tag[2] or ""):
            if name.lower() in ("id", "name"):
                yield html.unescape("".join(values))


def anchors(text: str) -> set[str]:
    """The anchors in a text: those of its headings, and those written by hand."""
    settings = SETTINGS.match(text)
    lines = list(without_fences(text[settings.end():] if settings else text, comments=False))
    labels = {m[1].lower() for m in (DEFINITION.match(line) for _, line in lines) if m}
    taken: dict[str, int] = {}  # each anchor of a heading, with the last number that was added to it
    for heading in headings(lines):
        name = first = anchor(heading, labels)
        while name in taken:
            taken[first] += 1
            name = f"{first}-{taken[first]}"
        taken[name] = 0
    return {*taken, *(name for part in paragraphs(lines) for name in by_hand(part))}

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
NAME = re.compile(r"(?:\\.|[^\[\]\\])+", re.S)  # of a target that stands elsewhere
LABEL = re.compile(r"\[([^\[\]]*)\]")
FOOTNOTE = re.compile(r"\^[^\s\[\]]+")
# A line that gives a name its target, which is in the second or third group. The target and the title may be on the next line.
DEFINITION = re.compile(
    rf" {{0,3}}\[(?!\s*\]|{FOOTNOTE.pattern}\])({NAME.pattern})\]:\s*(?:<([^<>\n]*)>|(?!<)(\S+))"
    r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?[ \t]*(?=\n|\Z)""", re.S)
# What hides a bracket: a backslash or code; and an address or a tag, which hold brackets of their own.
HIDDEN = re.compile(r"\\[!-/:-@\[-`{-~]|(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)", re.S)
ADDRESS = re.compile(
    r"<[a-z][a-z0-9+.-]+:[^\s<>]*>|(?:https?|ftp)://(?:[^\s<>\[\]]|\[[^\s\[\]]*\])*"
    r"""|<[a-z][a-z0-9-]*(?:\s+[a-z_:@][\w.:-]*(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'=<>`]+))?)*\s*/?>""", re.I)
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


class Missing(str):
    """A name in its brackets, as in `[the guide][name]`, that has no target in the file."""


def same(name: str) -> str:
    """A name in the form in which it is compared."""
    return " ".join(name.split()).casefold()


def blank(m: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", m[0])


def item_text(line: str) -> int:
    """Where the text of a list item starts in the line with its marker, or 0 if there is none, or a quote or indented code."""
    wide = line.expandtabs(4)
    around, rest = opened(wide)
    if not around or 0 in around or indent(rest) > 3:
        return 0
    width = len(wide) - len(rest.lstrip(" "))
    return next(at for at in range(len(line) + 1) if len(line[:at].expandtabs(4)) == width)


def definitions(text: str) -> tuple[list[re.Match[str]], str]:
    """The lines of a paragraph that give a target, and the paragraph with those and all code blanked, as long as before."""
    found = []
    start = item_text(text.partition("\n")[0])  # only the first line of a paragraph can have a marker
    m = DEFINITION.match(text, start)
    while m:  # those at the top come before any code, so a backtick in them starts none
        found.append(m)
        start = m.end() + 1
        m = DEFINITION.match(text, start)
    shown = re.sub(r"[^\n]", " ", text[:start]) + HIDDEN.sub(lambda m: blank(m) if m[1] else "xx", text[start:])
    while start < len(text):
        m = DEFINITION.match(text, start)
        if m and shown[m.start(1) - 1] == "[":
            found.append(m)
            shown = shown[:start] + blank(m) + shown[m.end():]
            start = m.end() + 1
        else:
            start = text.find("\n", start) + 1 or len(text)
    return found, shown


def uses(text: str, shown: str) -> Iterator[tuple[int, str]]:
    """The names that a paragraph uses, as in `[the guide][name]` and `[name][]`: where the bracket before each is, and the name.

    `shown` is the same text without what stands in code."""
    inline = {m.start() for m in INLINE.finditer(shown)}
    shown = INLINE.sub(lambda m: "]" + blank(m)[1:], shown)
    shown = ADDRESS.sub(blank, shown)
    opening: list[int] = []
    done = 0
    for bracket in re.finditer(r"[\[\]]", shown):
        here = bracket.start()
        if here < done:
            continue
        if bracket[0] == "[":
            opening.append(here)
            continue
        if not opening:
            continue
        start = opening.pop()
        label = LABEL.match(shown, here + 1)
        # With `(…)` after it, the second pair of brackets is the text of a link of its own.
        if not label or label.end() - 1 in inline or FOOTNOTE.fullmatch(text[start + 1:here]):
            continue
        at, name = (here + 1, text[label.start(1):label.end(1)]) if label[1] else (start, text[start + 1:here])
        if name.strip() and NAME.fullmatch(name) and not FOOTNOTE.fullmatch(name):
            yield at, name
            done = label.end()


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written.

    A target that stands on a line of its own is one too. A name that has none is `Missing`."""
    lines = list(without_fences(text))
    found: list[tuple[int, int, str]] = []  # the line, the place in it, and the link
    for number, line in lines:
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            found.append((number, link.start(), link[1] if link[1] is not None else link[2]))
    names = set()
    used = []
    for part in paragraphs(lines):
        if not part:
            continue
        # Quote marks are blanked only here: a line in a quote gives no target.
        given, shown = definitions("\n".join(line for _, line in part))
        whole = "\n".join(QUOTES.sub(blank, line) for _, line in part)
        shown = "\n".join(QUOTES.sub(blank, line) for line in shown.split("\n"))

        def place(at: int, whole: str = whole, first: int = part[0][0]) -> tuple[int, int]:
            return first + whole.count("\n", 0, at), at - whole.rfind("\n", 0, at) - 1

        for m in given:
            names.add(same(m[1]))
            group = 3 if m[2] is None else 2
            found.append((*place(m.start(group)), m[group]))
        used += [(*place(at), name) for at, name in uses(whole, shown)]
    for number, column, name in used:
        if same(name) not in names:
            found.append((number, column, Missing("[" + re.sub(r"\s*\n\s*", " ", name) + "]")))
    for number, _, link in sorted(found, key=lambda x: x[:2]):
        yield number, link


def anchor(heading: str, labels: set[str]) -> str:
    """The anchor that GitHub makes for the text of a heading. `labels` are those of the links that are defined, as `same` gives them."""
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
    text = re.sub(r"\]\[([^\[\]]+)\]", lambda m: "]" if same(m[1]) in labels else m[0], text)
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


def paragraphs(lines: list[tuple[int, str]]) -> Iterator[list[tuple[int, str]]]:
    """The numbered lines of a file as they are, with those together that a tag, a comment or code may go over."""
    together: list[tuple[int, str]] = []
    last = 0
    ended = quoted = False
    for number, line in lines:
        text = QUOTES.sub("", line)
        in_quote = text != line
        if ended or number > last + 1 or NO_TEXT.match(text) or UNDERLINE.fullmatch(text) or (in_quote and not quoted):
            yield together
            together = []
        together.append((number, line))
        ended = not text.strip() or bool(HEADING.match(text) or UNDERLINE.fullmatch(text))
        last, quoted = number, in_quote
    yield together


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
    parts = ["\n".join(line for _, line in part) for part in paragraphs(lines)]
    labels = {same(m[1]) for part in parts for m in definitions(part)[0]}
    taken: dict[str, int] = {}  # each anchor of a heading, with the last number that was added to it
    for heading in headings(lines):
        name = first = anchor(heading, labels)
        while name in taken:
            taken[first] += 1
            name = f"{first}-{taken[first]}"
        taken[name] = 0
    return {*taken, *(name for part in parts
                      for name in by_hand("\n".join(QUOTES.sub("", line) for line in part.split("\n"))))}

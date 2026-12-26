"""Finding links in the text of a Markdown file."""
from __future__ import annotations

import re
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
COMMENT = re.compile(r" {0,3}<!--")  # at the start of a line, it may hide the lines that follow
# The marks of the quotes and list items that a line may start with, once its tabs are spaces. An item may be empty.
CONTAINERS = re.compile(r"(?: *(?:> ?|(?:[-+*]|[0-9]{1,9}[.)])(?: +|$)))*")
# Code between backticks, perhaps over lines. A backtick after a backslash opens none.
CODE = re.compile(r"(?<!`)(?<!(?<!\\)\\)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>\n]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")
# A line that gives a target, `[name]: file.md "title"`, perhaps as the start of a list item. A name that starts with ^
# is a footnote.
NAMED = re.compile(r"(?: {0,3}(?:[-+*]|[0-9]{1,9}[.)])[ \t]{1,4})* {0,3}\[(?!\^)((?:[^\[\]\\]|\\.)+)\]:(.*)")
NAME_OPENED = re.compile(r"(?: {0,3}(?:[-+*]|[0-9]{1,9}[.)])[ \t]{1,4})* {0,3}\[(?!\^)(?:[^\[\]\\]|\\.)*")  # not closed
AFTER_NAME = re.compile(r"""\s*(?:<([^<>]*)>|([^\s<]\S*))(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*""")
TITLE_OPENED = re.compile(r"""\s*(?:<[^<>]*>|[^\s<]\S*)\s+(?:"[^"]*|'[^']*|\([^()]*)""")  # and not closed
# A blank line, or the start of a heading, quote or list item: a title can't run on into it.
NEW_BLOCK = re.compile(r"\s*$| {0,3}(?:#{1,6}(?:\s|$)|>|(?:[-+*]|1[.)])\s)")
# The marks of quotes and list items at the start of a line, as in CONTAINERS, but with its tabs.
MARKS = re.compile(r"(?:[ \t]*(?:>[ \t]?|(?:[-+*]|[0-9]{1,9}[.)])(?:[ \t]+|$)))*")
# A line that is never one text with its neighbours: a heading, a rule, or the line below a heading.
ALONE = re.compile(r" {0,3}(?:#{1,6}(?:\s|$)|(?:=+|-+|([-*_])(?:[ \t]*\1){2,})[ \t]*$)")
# The line below the head of a table.
TABLE = re.compile(r"(?=.*\|)[ \t]*\|?[ \t]*:?-+:?[ \t]*(?:\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$")
# A web address, on its own or in <>. Its brackets are no part of the text around it.
ADDRESS = re.compile(r"<[a-z][a-z0-9+.-]+:[^<>\s]*>|https?://(?:[^\s<>\[\]]|\[[^\s\[\]]*\])*", re.I)
# A bracket, or a character after a backslash. After a ] there may be the name of a target.
BRACKET = re.compile(r"\\.|\[|\](?:\[((?:[^\[\]\\]|\\.)*)\])?", re.S)


class NoReference(str):
    """A name in brackets that is used as a target, without a line that gives one."""


def without_fences(text: str, comments: bool = False,
                   commented: set[int] | None = None) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences.

    With `comments`, the lines of a comment over several lines are left out too,
    and their numbers are put into `commented`.
    """
    fence, quotes, indent = "", 0, 0  # of the open block: its fence or "<!--", and the quote and list item it is in
    for number, written in enumerate(text.split("\n"), 1):
        line = written.expandtabs(4)  # as Markdown counts them, for how far a line is indented
        if fence:
            quoted = re.match(r"(?: *> ?){%d}" % quotes, line)
            inside = line[quoted.end():] if quoted else ""
            if quoted and (not inside.strip() or not inside[:indent].strip(" ")):
                mark = FENCE.match(inside[indent:])
                if fence == "<!--":
                    if commented is not None:
                        commented.add(number)
                    if "-->" in inside:
                        fence = ""
                elif mark and mark[1].startswith(fence) and not mark[2].strip():
                    fence = ""
                continue
            fence = ""  # the quote or the list item has ended, and the block with it
        start = CONTAINERS.match(line).end()
        mark = FENCE.match(line[start:])
        comment = COMMENT.match(line[start:]) if comments else None
        if mark and not (mark[1][0] == "`" and "`" in mark[2]):
            fence = mark[1]
        elif comment and "-->" not in line[start + comment.end() - 2:]:  # -2: <!--> is a whole comment
            fence = "<!--"
            if commented is not None:
                commented.add(number)
        else:
            yield number, written
            continue
        quotes = line[:start].count(">")
        indent = len(re.sub(r".*> ?", "", line[:start]))


def key(name: str) -> str:
    """Names are the same if they differ only in letter case or in the amount of space."""
    return " ".join(name.split()).casefold()


def blocks(lines: dict[int, str]) -> Iterator[dict[int, str]]:
    """The lines that are read as one text, such as those of a paragraph, by their numbers.

    There are spaces for the marks of quotes and list items.
    """
    block: dict[int, str] = {}
    last, quotes = 0, 0
    ended = True  # the line before can't go on
    listed = table = False
    for number, line in lines.items():
        if number != last + 1:
            ended, table = True, False
        marks = MARKS.match(line)[0]
        item = re.search(r"[^\s>]", marks)
        if item and not ended and not listed and re.match(r"(?!1[.)])[0-9]", marks[item.start():]):
            marks, item = marks[:item.start()], None  # only a 1 starts a list within a paragraph
        text = line[len(marks):]
        if not text.strip():
            table = False
        elif TABLE.match(text) and not ended:
            table = True
            head = block.popitem()
            if block:
                yield block
            block = dict([head])
        alone = table or not text.strip() or bool(ALONE.match(text))
        if ended or alone or item or marks.count(">") > quotes:
            if block:
                yield block
            block, quotes = {}, marks.count(">")
            listed = bool(item) or listed and (not ended or not line.strip() or line[0].isspace())
        block[number] = " " * len(marks) + text
        last, ended = number, alone
    if block:
        yield block


def in_code(lines: dict[int, str]) -> set[int]:
    """The numbers of the lines that stand as a whole in code that began on a line before and ends on one after."""
    found: set[int] = set()
    for block in blocks(lines):
        numbers, text = list(block), "\n".join(block.values())
        for code in CODE.finditer(text):
            first = text.count("\n", 0, code.start())
            found.update(numbers[first + 1:first + code[0].count("\n")])
    return found


def definitions(lines: dict[int, str]) -> tuple[dict[int, tuple[str, str]], set[int]]:
    """The lines that give a target: by their number, the name and the target.

    With them, the numbers of the further lines that they run onto.
    """
    found: dict[int, tuple[str, str]] = {}
    further: set[int] = set()

    def goes_on(number: int) -> bool:
        return not NEW_BLOCK.match(lines.get(number + 1, ""))

    for number, line in lines.items():
        if number in further:
            continue
        last = number
        while NAME_OPENED.fullmatch(line) and goes_on(last):
            last += 1
            line += "\n" + lines[last]
        named = NAMED.fullmatch(line)
        if not named or not named[1].strip():
            continue
        rest = named[2]
        if not rest.strip():  # the target may be on the next line
            last += 1
            rest = lines.get(last, "")
        while TITLE_OPENED.fullmatch(rest) and goes_on(last):
            last += 1
            rest += "\n" + lines[last]
        target = AFTER_NAME.fullmatch(rest)
        if target:
            found[number] = named[1], target[1] if target[1] is not None else target[2]
            further.update(range(number + 1, last + 1))
    return found, further


def uses(text: str, shown: str) -> Iterator[tuple[int, int, str]]:
    """The places `[text][name]` and `[name][]` of a text: where the first ] and the last ] are, and the name.

    `shown` is the text with spaces for what is not text, at the same places.
    """
    opened: list[int | None] = []  # where each open [ is, or None for one after a backslash
    for bracket in BRACKET.finditer(shown):
        if bracket[0] == "[":
            opened.append(bracket.start())
        elif bracket[0] == "\\[":
            opened.append(None)
        elif bracket[0][0] == "]":
            start = opened.pop() if opened else None
            if start is None or bracket[1] is None:
                continue
            before = text[start + 1:bracket.start()]
            if before.startswith("^") and text[start - 1:start] != "!":  # a footnote, then ordinary text
                continue
            name = text[bracket.start(1):bracket.end(1)] if bracket[1] else before
            if name.strip() and not name.startswith("^"):
                yield bracket.start(), bracket.end() - 1, name


def blank(m: re.Match) -> str:
    return " " * len(m[0])


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written.

    A link over several lines has the number of the line where its text ends. A name that no line gives
    a target for comes as a `NoReference`, in brackets and on one line.
    """
    lines = dict(without_fences(text))
    code = in_code(lines)
    named, further = definitions({number: line for number, line in lines.items() if number not in code})
    names = {key(name) for name, _ in named.values()}
    found = [(number, link) for number, (_, link) in named.items()]
    for block in blocks({n: line for n, line in lines.items() if n not in named and n not in further}):
        numbers, written = list(block), "\n".join(block.values())
        shown = CODE.sub(blank, written)
        # The links, by where the ] after their text is. First the inline ones.
        links = {m.start(): m[1] if m[1] is not None else m[2] for m in INLINE.finditer(shown)}
        text_only = ADDRESS.sub(blank, INLINE.sub(lambda m: "]" + " " * (len(m[0]) - 1), shown))
        missing: dict[int, str] = {}
        for at, end, name in uses(written, text_only):
            if key(name) in names:
                links.pop(end, None)  # `[a][name](x)` uses the name, and (x) is text
            elif end not in links:  # else `[a][name](x)` is [a] as text, then a link
                missing[at] = NoReference("[" + re.sub(r"\s*\n\s*", " ", name) + "]")
        links.update(missing)
        found += [(numbers[written.count("\n", 0, at)], links[at]) for at in sorted(links)]
    yield from sorted(found, key=lambda f: f[0])

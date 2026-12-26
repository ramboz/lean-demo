"""Finding links in the text of a Markdown file."""
from __future__ import annotations

import re
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
COMMENT = re.compile(r" {0,3}<!--")  # at the start of a line, it may hide the lines that follow
# The marks of the quotes and list items that a line may start with, once its tabs are spaces. An item may be empty.
CONTAINERS = re.compile(r"(?: *(?:> ?|(?:[-+*]|[0-9]{1,9}[.)])(?: +|$)))*")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")
# A line that gives a target, `[name]: file.md "title"`, perhaps as the start of a list item. A name that starts with ^
# is a footnote.
NAMED = re.compile(r"(?: {0,3}(?:[-+*]|[0-9]{1,9}[.)])[ \t]{1,4})* {0,3}\[(?!\^)((?:[^\[\]\\]|\\.)+)\]:(.*)")
AFTER_NAME = re.compile(r"""\s*(?:<([^<>]*)>|([^\s<]\S*))(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*""")
TITLE_OPENED = re.compile(r"""\s*(?:<[^<>]*>|[^\s<]\S*)\s+(?:"[^"]*|'[^']*|\([^()]*)""")  # and not closed
# A blank line, or the start of a heading, quote or list item: a title can't run on into it.
NEW_BLOCK = re.compile(r"\s*$| {0,3}(?:#{1,6}(?:\s|$)|>|(?:[-+*]|1[.)])\s)")
# A web address, on its own or in <>. Its brackets are no part of the text around it.
ADDRESS = re.compile(r"<[a-z][a-z0-9+.-]+:[^<>\s]*>|https?://(?:[^\s<>\[\]]|\[[^\s\[\]]*\])*", re.I)
# A bracket, or a character after a backslash. After a ] there may be the name of a target.
BRACKET = re.compile(r"\\.|\[|\](?:\[((?:[^\[\]\\]|\\.)*)\])?")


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


def definitions(lines: dict[int, str]) -> tuple[dict[int, tuple[str, str]], set[int]]:
    """The lines that give a target: by their number, the name and the target.

    With them, the numbers of the further lines that their titles run onto.
    """
    found: dict[int, tuple[str, str]] = {}
    titles: set[int] = set()
    for number, line in lines.items():
        named = NAMED.fullmatch(line)
        if number in titles or not named or not named[1].strip():
            continue
        rest, last = named[2], number
        if not rest.strip():  # the target may be on the next line
            last += 1
            rest = lines.get(last, "")
        first = last
        while TITLE_OPENED.fullmatch(rest) and not NEW_BLOCK.match(lines.get(last + 1, "")):
            last += 1
            rest += "\n" + lines[last]
        target = AFTER_NAME.fullmatch(rest)
        if target:
            found[number] = named[1], target[1] if target[1] is not None else target[2]
            titles.update(range(first + 1, last + 1))
    return found, titles


def uses(line: str, shown: str) -> Iterator[tuple[int, int, str]]:
    """The places `[text][name]` and `[name][]` of a line: where each starts and ends, and the name.

    `shown` is the line with spaces for what is not text, at the same places.
    """
    opened: list[int | None] = []  # where each open [ is, or None for one after a backslash
    for bracket in BRACKET.finditer(shown):
        if bracket[0] == "[":
            opened.append(bracket.start())
        elif bracket[0] == "\\[":
            opened.append(None)
        elif bracket[0][0] == "]":
            # Without a [ on this line, the text began on a line before.
            start = opened.pop() if opened else -1
            if start is None or bracket[1] is None:
                continue
            text = line[start + 1:bracket.start()] if start >= 0 else ""
            if text.startswith("^") and line[start - 1:start] != "!":  # a footnote, then ordinary text
                continue
            name = line[bracket.start(1):bracket.end(1)] if bracket[1] else text
            if name.strip() and not name.startswith("^"):
                yield bracket.start(), bracket.end() - 1, name


def blank(m: re.Match) -> str:
    return " " * len(m[0])


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written.

    A name that no line gives a target for comes as a `NoReference`, in brackets.
    """
    lines = dict(without_fences(text))
    named, titles = definitions(lines)
    names = {key(name) for name, _ in named.values()}
    for number, line in lines.items():
        if number in named:
            yield number, named[number][1]
            continue
        if number in titles:
            continue
        shown = CODE.sub(blank, line)
        # The inline links, by where their ] is.
        inline = {m.start(): m[1] if m[1] is not None else m[2] for m in INLINE.finditer(shown)}
        missing: list[tuple[int, str]] = []
        text_only = ADDRESS.sub(blank, INLINE.sub(lambda m: "]" + " " * (len(m[0]) - 1), shown))
        for at, end, name in uses(line, text_only):
            if key(name) in names:
                inline.pop(end, None)  # `[a][name](x)` uses the name, and (x) is text
            elif end not in inline:  # else `[a][name](x)` is [a] as text, then a link
                missing.append((at, NoReference(f"[{name}]")))
        for _, link in sorted([*inline.items(), *missing], key=lambda f: f[0]):
            yield number, link

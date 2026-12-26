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


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written."""
    for number, line in without_fences(text):
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            yield number, link[1] if link[1] is not None else link[2]

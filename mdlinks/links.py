"""Finding links in the text of a Markdown file."""
from __future__ import annotations

import re
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# The marks of the quotes and list items that a line may start with.
CONTAINERS = re.compile(r"(?: *(?:> ?|(?:[-+*]|[0-9]{1,9}[.)]) +))*")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")


def without_fences(text: str) -> Iterator[tuple[int, str]]:
    """Each line with its number, but for blocks of code between fences."""
    fence, quotes, indent = "", 0, 0  # of the open block: its fence, and the quote and list item it is in
    for number, line in enumerate(text.split("\n"), 1):
        if fence:
            quoted = re.match(r"(?: *> ?){%d}" % quotes, line)
            inside = line[quoted.end():] if quoted else ""
            if quoted and (not inside.strip() or not inside[:indent].strip(" ")):
                mark = FENCE.match(inside[indent:])
                if mark and mark[1].startswith(fence) and not mark[2].strip():
                    fence = ""
                continue
            fence = ""  # the quote or the list item has ended, and the block with it
        start = CONTAINERS.match(line).end()
        mark = FENCE.match(line[start:])
        if mark and not (mark[1][0] == "`" and "`" in mark[2]):
            fence, quotes = mark[1], line[:start].count(">")
            indent = len(re.sub(r".*> ?", "", line[:start]))
        else:
            yield number, line


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written."""
    for number, line in without_fences(text):
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            yield number, link[1] if link[1] is not None else link[2]

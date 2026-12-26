"""The anchors that the headings of a Markdown file give, as GitHub makes them."""
from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from html import unescape

from .links import CODE, CONTAINERS, without_fences

HEADING = re.compile(r" {0,3}#{1,6} (.*)")
CLOSING = re.compile(r"(?:^| )#+ *$")  # the # that may end a heading
# What is shown as it stands: what is in code, and a character after a backslash.
AS_IT_STANDS = re.compile(r"(?<![`\\])(`+)(?!`)(.+?)(?<!`)\1(?!`)|\\([!-/:-@\[-`{-~])")
TEXT = r"\[((?:[^\[\]]|\[[^\[\]]*\])*)\]"
TARGET = r"(?:\((?:[^()]|\([^()]*\))*\)|\[[^\[\]]*\])"
IMAGE = re.compile("!" + TEXT + TARGET)
LINK = re.compile(TEXT + TARGET)
TAG = re.compile(r"<!--.*?-->|</?[a-zA-Z][a-zA-Z0-9-]*(?:\s[^<>]*)?/?>")
EMPHASIS = re.compile(r"(?<!\w)(_+)(?=[^\s_])(.+?)(?<=[^\s_])\1(?!\w)")  # the * ones go with the punctuation


UNDERLINE = re.compile(r" {0,3}(?:=+|-+)[ \t]*$")
# A line that is no text to underline: a # heading, a rule of * or _, or a comment.
NO_TEXT = re.compile(r" {0,3}(?:#{1,6}(?: |$)|([*_])(?:[ \t]*\1){2,}[ \t]*$|<!--)")
# A tag <a> with its attributes. A backslash before it makes it text.
ATTRIBUTE = r"""\s+([^\s"'<>/=]+)(?:\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?"""
A_TAG = re.compile(r"(?<!\\)<a((?:%s)*)\s*/?>" % ATTRIBUTE, re.I)
COMMENTED = re.compile(r"<!--.*?-->")


def shown(heading: str) -> str:
    """The text of a heading as a reader sees it, but for `*`, `~` and brackets, which no anchor holds."""
    kept: list[str] = []

    def keep(m: re.Match) -> str:
        kept.append(m[2] if m[3] is None else m[3])
        return f"\0{len(kept) - 1}\0"

    text = AS_IT_STANDS.sub(keep, heading.replace("\0", ""))
    text = LINK.sub(r"\1", IMAGE.sub("", text))
    text = unescape(EMPHASIS.sub(r"\2", TAG.sub("", text)))
    return re.sub("\0([0-9]+)\0", lambda m: kept[int(m[1])], text)


def anchor(text: str) -> str:
    """The anchor of a heading with this text, before it is numbered."""
    text = shown(text).lower()
    # Marks (category M) are parts of letters, such as an accent that is stored apart from its letter.
    return "".join(c for c in text if c in " -_" or unicodedata.category(c)[0] in "LM"
                   or unicodedata.category(c) == "Nd").replace(" ", "-")


def without_settings(text: str) -> str:
    """The text with empty lines in place of a block of settings at its top, between two lines `---`."""
    lines = text.split("\n")
    if lines[0].rstrip() == "---":
        for end in range(1, len(lines)):
            if lines[end].rstrip() == "---":
                return "\n".join([""] * (end + 1) + lines[end + 1:])
    return text


def headings(text: str) -> Iterator[str]:
    """The text of each heading, in the order of the file."""
    lines = text.split("\n")
    commented: set[int] = set()
    shown_lines = dict(without_fences(text, comments=True, commented=commented))

    def may_stand_before(number: int) -> bool:
        if number in commented:
            return False
        if number not in shown_lines:  # nothing, or a block of code
            return True
        line = lines[number - 1]
        return not line.strip() or bool(UNDERLINE.match(line) or HEADING.match(line))

    for number, line in shown_lines.items():
        heading = HEADING.match(line)
        if heading:
            yield CLOSING.sub("", heading[1].strip()).strip()
        elif (line.strip() and UNDERLINE.match(shown_lines.get(number + 1, ""))
              and not (UNDERLINE.match(line) or NO_TEXT.match(line) or CONTAINERS.match(line.expandtabs(4)).end())
              and may_stand_before(number - 1)):
            yield line.strip()


def by_hand(text: str) -> Iterator[str]:
    """The anchors that tags `<a id="…">` and `<a name="…">` give."""
    for _, line in without_fences(text, comments=True):
        for tag in A_TAG.finditer(COMMENTED.sub("", CODE.sub(" ", line))):
            for name, *values in re.findall(ATTRIBUTE, tag[1]):
                if name.lower() in ("id", "name"):
                    yield unescape("".join(values))


def anchors(text: str) -> set[str]:
    text = without_settings(text)
    taken: dict[str, int] = {}  # each anchor of a heading, with the last number that was tried for it
    for heading in headings(text):
        first = free = anchor(heading)
        while free in taken:
            taken[first] += 1
            free = f"{first}-{taken[first]}"
        taken[free] = 0
    return set(taken).union(by_hand(text))

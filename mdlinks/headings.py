"""The anchors that the headings of a Markdown file give, as GitHub makes them."""
from __future__ import annotations

import re
import unicodedata
from html import unescape

from .links import without_fences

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


def anchor(heading: str) -> str:
    text = shown(CLOSING.sub("", heading.strip()).strip()).lower()
    # Marks (category M) are parts of letters, such as an accent that is stored apart from its letter.
    return "".join(c for c in text if c in " -_" or unicodedata.category(c)[0] in "LM"
                   or unicodedata.category(c) == "Nd").replace(" ", "-")


def anchors(text: str) -> set[str]:
    found = (HEADING.match(line) for _, line in without_fences(text, comments=True))
    return {anchor(m[1]) for m in found if m}

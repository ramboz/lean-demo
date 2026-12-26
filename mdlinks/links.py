"""Finding links and headings in the text of a Markdown file."""
from __future__ import annotations

import bisect
import html
import re
import unicodedata
from collections.abc import Iterator

FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
# The markers of the list items that start on a line, such as `- ` or `1. - `.
ITEM = re.compile(r"(?: *(?:[-+*]|\d{1,9}[.)]) {1,4}(?! ))+")
CODE = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
# What stands in the round brackets: <a file> or a name that may hold a pair of brackets, and perhaps a title.
INLINE = re.compile(r"""\]\(\s*(?:<([^<>]*)>|((?:[^\s()<>]|\([^\s()<>]*\))+))(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)""")

IMAGE = re.compile(r"!\[[^\[\]]*" + INLINE.pattern)
HEADING = re.compile(r" {0,3}#{1,6} (.*)")
DEFINITION = re.compile(r" {0,3}\[([^\[\]]+)\]:")
# A name in square brackets. One that starts with `^` is a footnote's.
LABEL = r"\[((?:\\.|[^\[\]\\])*)\]"
NAMED = re.compile(r"\[(?!\^)((?:\\.|[^\[\]\\])+)\]:")
REFERENCE = re.compile(LABEL)
# What may follow `[name]:`, the target and perhaps a title.
TARGET = re.compile(r"""\s*(?:<([^<>]*)>|([^\s<]\S*))(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*$""")
# For a line that is left out: quote marks, list markers and indentation before the name, and any title.
BEFORE_NAME = re.compile(r"(?:[ \t>]|(?:[-+*]|\d{1,9}[.)])[ \t])*")
ANY_TARGET = re.compile(r"""\s*(?:<[^<>]*>|[^\s<]\S*)(?:\s+["'(].*)?\s*$""")
AUTOLINK = re.compile(r"<[a-z][a-z0-9+.-]+:[^\s<>]*>", re.I)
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


class NoReference(str):
    """A name such as `[guide]` that is used for a link, without a line that gives its target."""


def normalised(label: str) -> str:
    """A name in the form in which two are compared."""
    return " ".join(label.split()).casefold()


Found = tuple[int, int, str]  # the line, the place in the line, and the link


def definitions(lines: list[tuple[int, str]]) -> tuple[set[str], list[Found], set[int]]:
    """The names that are given a target, the targets to check, and the numbers of the lines that these take up."""
    names: set[str] = set()
    targets: list[Found] = []
    taken: set[int] = set()
    for index, (number, line) in enumerate(lines):
        item = ITEM.match(line)
        start = item.end() if item else 0
        start += len(line[start:]) - len(line[start:].lstrip(" "))
        named = NAMED.match(line, start)
        if named and len(line) - len(line.lstrip(" ")) <= 3 and named[1].strip():
            where, rest = number, line[named.end():]
            if not rest.strip() and index + 1 < len(lines) and lines[index + 1][0] == number + 1:
                where, rest = lines[index + 1]
            target = TARGET.match(rest)
            if target:
                names.add(normalised(named[1]))
                targets.append((where, 0, target[1] if target[1] is not None else target[2]))
                taken.update((number, where))
                continue
        # A line that is left out on purpose gives no target to check, but the name isn't missing either.
        before = BEFORE_NAME.match(line)
        named = NAMED.match(line, before.end() if before else 0)
        if named and ANY_TARGET.match(line, named.end()):
            names.add(normalised(named[1]))
    return names, targets, taken


def paragraphs(lines: list[tuple[int, str]], taken: set[int]) -> Iterator[list[tuple[int, str]]]:
    """The runs of lines that a link's text may stretch over."""
    run: list[tuple[int, str]] = []
    for number, line in lines:
        breaks = number in taken or not line.strip() or HEADING.match(line)
        if run and (breaks or number != run[-1][0] + 1):
            yield run
            run = []
        if not breaks:
            run.append((number, line))
        elif number not in taken and line.strip():
            yield [(number, line)]
    if run:
        yield run


def hidden(line: str) -> str:
    """A line with whatever can't hold a reference blotted out, each character by another one."""
    def blot(m: re.Match[str]) -> str:
        return "\1" * len(m[0])

    line = CODE.sub(blot, line)
    line = INLINE.sub(lambda m: "]" + "\1" * (len(m[0]) - 1), line)
    return AUTOLINK.sub(blot, line)


def missing_references(run: list[tuple[int, str]], names: set[str]) -> Iterator[Found]:
    """The uses in a paragraph of names that have no target."""
    written = "\n".join(line for _, line in run)
    shown = "\n".join(hidden(line) for _, line in run)
    starts = [0]
    for _, line in run:
        starts.append(starts[-1] + len(line) + 1)
    opened: list[int] = []
    i = 0
    while i < len(shown):
        if shown[i] == "\\":
            i += 1
        elif shown[i] == "[":
            opened.append(i)
        elif shown[i] == "]" and opened:
            text = written[opened.pop() + 1:i]
            use = REFERENCE.match(shown, i + 1)
            if text.startswith("^"):  # a footnote, and whatever follows it is ordinary text
                while use:
                    i = use.end() - 1
                    use = REFERENCE.match(shown, i + 1)
            elif use:
                label = written[use.start(1):use.end(1)] or text
                if label.strip() and not label.startswith("^") and normalised(label) not in names:
                    at = bisect.bisect_right(starts, i) - 1
                    yield run[at][0], i - starts[at], NoReference("[" + label.replace("\n", " ") + "]")
                i = use.end() - 1
        i += 1


def find(text: str) -> Iterator[tuple[int, str]]:
    """The links and images in a text: the number of the line, and the link as it is written.

    A name that is used without a target comes as a `NoReference`.
    """
    lines = list(without_fences(text))
    names, found, taken = definitions(lines)
    for number, line in lines:
        if number in taken:
            continue
        shown = CODE.sub(lambda m: " " * len(m[0]), line)
        for link in INLINE.finditer(shown):
            found.append((number, link.start(), link[1] if link[1] is not None else link[2]))
    for run in paragraphs(lines, taken):
        found += missing_references(run, names)
    for number, _, link in sorted(found, key=lambda f: f[:2]):
        yield number, link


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
    text = re.sub(r"\]\[([^\[\]]+)\]", lambda m: "]" if normalised(m[1]) in labels else m[0], text)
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
    labels = {normalised(m[1]) for m in map(DEFINITION.match, lines) if m}
    headings = (m[1].strip() for m in map(HEADING.match, lines) if m)
    # A heading may end in a row of `#`, which isn't part of its text.
    return {anchor(re.sub(r"(?:^|[ \t])#+$", "", h).strip(), labels) for h in headings}

"""Following the links of all Markdown files in a folder."""
from __future__ import annotations

import errno
import functools
import os
import posixpath
import re
import stat
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import NamedTuple, Optional
from urllib.parse import quote, unquote

from .links import anchors, find, replace

SUFFIXES = (".md", ".markdown")
SCHEME = re.compile(r"[a-z][a-z0-9+.-]+:|//", re.I)


class Problem(NamedTuple):
    path: str  # from the folder that is checked, with forward slashes
    line: Optional[int]  # None if it is about the whole file
    link: Optional[str]
    text: str
    unknown: bool = False  # not checked, so neither good nor broken

    def __str__(self) -> str:
        where = self.path if self.line is None else f"{self.path}:{self.line}: {self.link}"
        return f"{where}: {self.problem}"

    @property
    def problem(self) -> str:
        return f"unknown: {self.text}" if self.unknown else self.text


class Unreadable(Exception):
    pass


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        raise Unreadable("not UTF-8") from None
    except OSError as e:
        raise Unreadable(e.strerror) from None


def markdown_files(folder: Path) -> tuple[list[str], list[Problem]]:
    """The Markdown files below a folder, sorted, and the folders that can't be read."""
    found, closed = [], []

    def name(path: str) -> str:
        return Path(path).relative_to(folder).as_posix()

    def failed(e: OSError) -> None:
        closed.append(Problem(name(e.filename), None, None, e.strerror, unknown=True))

    for here, folders, files in os.walk(folder, onerror=failed):
        folders[:] = [f for f in folders if not f.startswith(".") and f != "node_modules"]
        found += [name(os.path.join(here, f)) for f in files if f.lower().endswith(SUFFIXES)]
    return sorted(found), closed


Anchors = Callable[[Path], "set[str]"]  # of the headings in a file


def anchors_in(path: Path) -> set[str]:
    return anchors(read(path))


def check_link(folder: Path, path: str, line: int, link: str, anchors_of: Anchors) -> Optional[Problem]:
    """What is wrong with one link in the file `path`, or None."""
    if SCHEME.match(link):
        return None
    # Decoded after the split, so that %23 is part of the name. Bytes that aren't UTF-8 stay as they are.
    name, _, fragment = link.partition("#")
    target = unquote(name, errors="surrogateescape")
    heading = unquote(fragment)
    file = folder / path
    if target:
        start = folder if target.startswith("/") else file.parent
        file = start / target.lstrip("/")
    try:
        mode = os.stat(file).st_mode
    except (FileNotFoundError, NotADirectoryError, ValueError):  # ValueError: no name can hold %00
        return Problem(path, line, link, "no such file")
    except OSError as e:
        if e.errno == errno.EILSEQ:  # macOS has no file with a name that isn't UTF-8
            return Problem(path, line, link, "no such file")
        return Problem(path, line, link, e.strerror, unknown=True)
    if heading in ("", "top") or not (stat.S_ISREG(mode) and file.name.lower().endswith(SUFFIXES)):
        return None
    try:
        found = anchors_of(file)
    except Unreadable as e:
        return Problem(path, line, link, str(e), unknown=True)
    return None if heading in found else Problem(path, line, link, "no such heading")


def check_file(folder: Path, path: str, anchors_of: Anchors) -> Iterator[Problem]:
    try:
        text = read(folder / path)
    except Unreadable as e:
        yield Problem(path, None, None, str(e), unknown=True)
        return
    for line, link in find(text):
        problem = check_link(folder, path, line, link, anchors_of)
        if problem:
            yield problem


def check(folder: Path) -> tuple[int, list[Problem]]:
    """How many Markdown files there are in a folder, and what is wrong with them, sorted by file."""
    files, problems = markdown_files(folder)
    anchors_of = functools.lru_cache(maxsize=None)(anchors_in)  # many links may point to one file
    for path in files:
        problems += check_file(folder, path, anchors_of)
    return len(files), sorted(problems, key=lambda p: p.path)


def fix(folder: Path) -> list[Problem]:
    """Correct each link to a file that has moved, if just one file has its name. Returns what was changed."""
    by_name: dict[str, list[str]] = {}
    for here, folders, names in os.walk(folder):
        folders[:] = [f for f in folders if not f.startswith(".") and f != "node_modules"]
        for name in names:
            by_name.setdefault(name, []).append(Path(here, name).relative_to(folder).as_posix())
    changes = []
    anchors_of = functools.lru_cache(maxsize=None)(anchors_in)
    for path in markdown_files(folder)[0]:
        def new(line: int, link: str, path: str = path) -> Optional[str]:
            problem = check_link(folder, path, line, link, anchors_of)
            name, mark, fragment = link.partition("#")
            found = by_name.get(posixpath.basename(unquote(name)), [])
            if not problem or problem.text != "no such file" or len(found) != 1:
                return None
            other = quote(posixpath.relpath(found[0], posixpath.dirname(path) or ".")) + mark + fragment
            changes.append(Problem(path, line, link, f"now {other}"))
            return other

        try:
            old = (folder / path).read_bytes().decode("utf-8")
        except (OSError, UnicodeDecodeError):  # the check reports it as unknown
            continue
        text = replace(old, new)
        if text != old:
            (folder / path).write_bytes(text.encode("utf-8"))
    return changes

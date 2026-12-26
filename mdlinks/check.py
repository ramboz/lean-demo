"""Following the links of all Markdown files in a folder."""
from __future__ import annotations

import os
import re
import stat
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple, Optional
from urllib.parse import unquote

from .headings import anchors
from .links import NoReference, find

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
        return f"{where}: {self.message}"

    @property
    def message(self) -> str:
        return f"unknown: {self.text}" if self.unknown else self.text

    def as_dict(self) -> dict:
        return {"path": self.path, "line": self.line, "link": self.link, "problem": self.message}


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


def check_link(folder: Path, path: str, line: int, link: str, anchors_of: Callable[[Path], set[str]]) -> Optional[Problem]:
    """What is wrong with one link in the file `path`, or None."""
    if isinstance(link, NoReference):
        return Problem(path, line, link, "no such reference")
    name, _, fragment = link.partition("#")  # split first: %23 is a # in the name
    target, fragment = unquote(name), unquote(fragment)
    if not target:
        if not fragment:
            return None
        file = folder / path
    else:
        start = folder if target.startswith("/") else (folder / path).parent
        file = start / target.lstrip("/")
    try:
        mode = os.stat(file).st_mode
    except (FileNotFoundError, NotADirectoryError, ValueError):  # ValueError: %00, which no name can hold
        return Problem(path, line, link, "no such file")
    except OSError as e:
        return Problem(path, line, link, e.strerror, unknown=True)
    if fragment in ("", "top") or not stat.S_ISREG(mode) or not file.name.lower().endswith(SUFFIXES):
        return None
    try:
        found = anchors_of(file)
    except Unreadable as e:
        return Problem(path, line, link, str(e), unknown=True)
    return None if fragment in found else Problem(path, line, link, "no such heading")


def is_checked(link: str) -> bool:
    """Whether mdlinks looks at a link: not at one with a scheme (ADR-0005)."""
    return isinstance(link, NoReference) or not SCHEME.match(link)


def check_file(folder: Path, path: str, anchors_of: Callable[[Path], set[str]]) -> tuple[int, list[Problem]]:
    """How many links of a file are checked, and what is wrong with the file or with them."""
    try:
        text = read(folder / path)
    except Unreadable as e:
        return 0, [Problem(path, None, None, str(e), unknown=True)]
    links = [(line, link) for line, link in find(text) if is_checked(link)]
    problems = (check_link(folder, path, line, link, anchors_of) for line, link in links)
    return len(links), [p for p in problems if p]


def check(folder: Path) -> tuple[int, int, list[Problem]]:
    """How many Markdown files and checked links there are in a folder, and what is wrong with them, sorted by file."""
    files, problems = markdown_files(folder)
    anchors_of = lru_cache(maxsize=None)(lambda file: anchors(read(file)))  # each file is read for them once
    links = 0
    for path in files:
        count, found = check_file(folder, path, anchors_of)
        links += count
        problems += found
    return len(files), links, sorted(problems, key=lambda p: p.path)


NOT_CHECKED = True

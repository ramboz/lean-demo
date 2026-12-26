"""Following the links of all Markdown files in a folder."""
from __future__ import annotations

import errno
import os
import re
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple, Optional
from urllib.parse import unquote

from .links import find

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
        return f"{where}: {'unknown: ' if self.unknown else ''}{self.text}"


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


def check_link(folder: Path, path: str, line: int, link: str) -> Optional[Problem]:
    """What is wrong with one link in the file `path`, or None."""
    if SCHEME.match(link):
        return None
    # Decoded after the split, so that %23 is part of the name. Bytes that aren't UTF-8 stay as they are.
    target = unquote(link.partition("#")[0], errors="surrogateescape")
    if not target:
        return None
    start = folder if target.startswith("/") else (folder / path).parent
    try:
        os.stat(start / target.lstrip("/"))
    except (FileNotFoundError, NotADirectoryError, ValueError):  # ValueError: no name can hold %00
        pass
    except OSError as e:
        if e.errno != errno.EILSEQ:  # macOS has no file with a name that isn't UTF-8
            return Problem(path, line, link, e.strerror, unknown=True)
    else:
        return None
    return Problem(path, line, link, "no such file")


def check_file(folder: Path, path: str) -> Iterator[Problem]:
    try:
        text = read(folder / path)
    except Unreadable as e:
        yield Problem(path, None, None, str(e), unknown=True)
        return
    for line, link in find(text):
        problem = check_link(folder, path, line, link)
        if problem:
            yield problem


def check(folder: Path) -> tuple[int, list[Problem]]:
    """How many Markdown files there are in a folder, and what is wrong with them, sorted by file."""
    files, problems = markdown_files(folder)
    for path in files:
        problems += check_file(folder, path)
    return len(files), sorted(problems, key=lambda p: p.path)

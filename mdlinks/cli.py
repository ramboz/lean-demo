"""The command line."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .check import Problem, check

FINE, BROKEN, UNKNOWN = 0, 1, 2


def counted(number: int, one: str, many: str) -> str:
    return f"{number} {one if number == 1 else many}"


def summary(files: int, links: int, problems: list[Problem]) -> str:
    """How much was looked at. What is unknown is named apart (ADR-0004)."""
    broken = sum(not p.unknown for p in problems)
    unknown_links = sum(p.unknown and p.link is not None for p in problems)
    unread = sum(p.link is None for p in problems)
    line = f"{counted(links, 'link', 'links')} in {counted(files, 'file', 'files')}, {broken} broken"
    if unknown_links:
        line += f", {counted(unknown_links, 'link', 'links')} unknown"
    if unread:
        line += f", {counted(unread, 'file or folder', 'files or folders')} unknown"
    return line


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mdlinks", description="Check the local links in a folder of Markdown files.")
    parser.add_argument("folder", type=Path, help="the folder to check, with the folders below it")
    parser.add_argument("--json", action="store_true", help="print the results as one JSON array")
    parser.add_argument("--summary", action="store_true", help="also say on stderr how many links and files there are")
    parser.add_argument("--quiet", action="store_true", help="print nothing on stdout, and only end with the exit code")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # a file's name may have letters that the terminal can't show
        stream.reconfigure(errors="backslashreplace")
    if not args.folder.is_dir():
        print(f"mdlinks: {args.folder} is not a folder", file=sys.stderr)
        return UNKNOWN
    files, links, problems = check(args.folder)
    if not args.quiet:
        if args.json:  # escaped to ASCII, so it is the same UTF-8 whatever the terminal is set to
            print(json.dumps([p.as_dict() for p in problems]))
        else:
            for problem in problems:
                print(problem)
    if args.summary:  # on stderr, as stdout is for the problems alone (ADR-0007)
        sys.stdout.flush()  # so that the line comes after them
        print(summary(files, links, problems), file=sys.stderr)
    if any(p.unknown for p in problems):
        return UNKNOWN
    if not files:
        print(f"mdlinks: no Markdown files in {args.folder}", file=sys.stderr)
        return UNKNOWN
    return BROKEN if problems else FINE

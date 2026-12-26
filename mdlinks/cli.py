"""The command line."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .check import Problem, check

FINE, BROKEN, UNKNOWN = 0, 1, 2


def counted(number: int, what: str) -> str:
    return f"{number} {what}" if number == 1 else f"{number} {what}s"


def summary(files: int, links: int, problems: list[Problem]) -> str:
    unknown = sum(p.unknown for p in problems)
    line = f"{counted(links, 'link')} in {counted(files, 'file')}, {len(problems) - unknown} broken"
    return f"{line}, {unknown} unknown" if unknown else line


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mdlinks", description="Check the local links in a folder of Markdown files.")
    parser.add_argument("folder", type=Path, help="the folder to check, with the folders below it")
    parser.add_argument("--json", action="store_true", help="print the results as a JSON array")
    parser.add_argument("--summary", action="store_true", help="also say on stderr how many links and files were looked at")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # a file's name may have letters that the terminal can't show
        stream.reconfigure(errors="backslashreplace")
    if not args.folder.is_dir():
        print(f"mdlinks: {args.folder} is not a folder", file=sys.stderr)
        return UNKNOWN
    files, links, problems = check(args.folder)
    if args.json:  # all in ASCII, with escapes, so that the terminal's encoding doesn't matter
        print(json.dumps([{"path": p.path, "line": p.line, "link": p.link, "problem": p.problem} for p in problems]))
    else:
        for problem in problems:
            print(problem)
    if args.summary:
        sys.stdout.flush()  # so that the line comes last if both streams go to one place
        print(summary(files, links, problems), file=sys.stderr)
    if any(p.unknown for p in problems):
        return UNKNOWN
    if not files:
        print(f"mdlinks: no Markdown files in {args.folder}", file=sys.stderr)
        return UNKNOWN
    return BROKEN if problems else FINE

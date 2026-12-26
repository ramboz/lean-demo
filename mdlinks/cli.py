"""The command line."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from .check import check, fix

FINE, BROKEN, UNKNOWN = 0, 1, 2


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="mdlinks", description="Check the local links in a folder of Markdown files.")
    parser.add_argument("folder", type=Path, help="the folder to check, with the folders below it")
    parser.add_argument("--json", action="store_true", help="print the results as a JSON array")
    parser.add_argument("--fix", action="store_true", help="correct the links to files that have moved")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):  # a file's name may have letters that the terminal can't show
        stream.reconfigure(errors="backslashreplace")
    if not args.folder.is_dir():
        print(f"mdlinks: {args.folder} is not a folder", file=sys.stderr)
        return UNKNOWN
    if args.fix:
        for change in fix(args.folder):
            print(change, file=sys.stderr if args.json else sys.stdout)  # the JSON has to stay readable
    files, problems = check(args.folder)
    if args.json:  # all in ASCII, with escapes, so that the terminal's encoding doesn't matter
        print(json.dumps([{"path": p.path, "line": p.line, "link": p.link, "problem": p.problem} for p in problems]))
    else:
        for problem in problems:
            print(problem)
    if any(p.unknown for p in problems):
        return UNKNOWN
    if not files:
        print(f"mdlinks: no Markdown files in {args.folder}", file=sys.stderr)
        return UNKNOWN
    return BROKEN if problems else FINE

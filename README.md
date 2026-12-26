# mdlinks

Checks the local links in a folder of Markdown files: are the file and the heading that a link points to there?

```
$ python3 -m mdlinks docs
guide/install.md:12: ../setup.md: no such file
index.md:3: guide/intro.md: no such file
index.md:8: guide/install.md#usage: no such heading
```

It needs Python 3.9 or newer and nothing else. To have a `mdlinks` command, run `python3 -m pip install .` in this folder.

## What it does

- It reads every `.md` and `.markdown` file in the folder and the folders below it. Folders whose name starts with a dot, and `node_modules`,
  are left out.
- It looks at links and images, `[text](file.md)` and `![text](picture.png)`. What stands in code isn't a link.
- The target may also stand on a line of its own: `[the guide][guide]` or `[guide][]` in the text, and `[guide]: guide.md` anywhere in the file. That
  line is checked, used or not. A name without such a line is reported as `[guide]: no such reference`. Letter case and the amount of space in a name
  don't matter. `[guide]` alone is seen as ordinary text, and `[^1]` as a footnote.
- A line that gives a target starts with at most three spaces, and its title holds no quote mark of its own kind. It may be the first line of a
  list item: `- [guide]: guide.md`. Others, and those in a quote, don't count.
- A link is followed from the file it stands in. One that starts with `/` is followed from the folder you gave.
- `%` and two hex digits in a link stand for a character, as on GitHub: `my%20notes.md` is the file `my notes.md`.
- Links with a scheme, such as `https://…` and `mailto:…`, are not looked at. mdlinks never uses the network.
- The part after `#` has to be an anchor in the Markdown file that the link points to, or in its own file if nothing stands before the
  `#`. It may be encoded with `%`, and otherwise has to match exactly. `#` alone and `#top` are always fine. For a folder or another kind of file, such
  as `tool.py#L10`, only the file or folder has to be there.
- A heading is a line that starts with one to six `#` and a space. Its anchor is made as on GitHub: the text as it is shown, in lower case, with only
  letters, digits, `-` and `_`, and a `-` for each space. `## What's new?` has the anchor `whats-new`. If that anchor
  is taken, it gets the first number that is free: `usage`, `usage-1`, `usage-2`.
- One line of text with a line of only `=` or only `-` below it is a heading too. Two or more lines of text above such a line are not seen as one.
- `<a id="old-name"></a>` and `<a name="old-name">` give the anchor `old-name`, but not in code or in a comment.
- A block at the very top of a file between two lines `---` holds settings, and gives no anchors.

## JSON

With `--json`, the results are printed as one JSON array, in the same order as the lines, and `[]` if there is nothing to report. The exit codes are
the same.

```
$ python3 -m mdlinks --json docs
[{"path": "guide.md", "line": 3, "link": "setup.md", "problem": "no such file"}]
```

`line` is a number, the others are texts. What could not be checked is in the array too, with a `problem` that starts with `unknown: `. If it is about
a whole file or folder, `line` and `link` are `null`. Letters outside ASCII are written as `\u` escapes, which any JSON reader turns back.

## Summary

With `--summary`, one line more says how much was looked at. It goes to stderr, so stdout holds only the problems, also with `--json`. The exit codes
are the same.

```
$ python3 -m mdlinks --summary docs
guide.md:3: setup.md: no such file
4 links in 2 files, 1 broken
```

Links with a scheme and links in code don't count. A link that is there twice counts twice. `[guide]: guide.md` counts as one, however often the name is
used, and so does each use of a name without such a line. If something could not be checked, the line ends with the number of those problems, files and
folders included: `4 links in 2 files, 1 broken, 1 unknown`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Everything was checked, and no link is broken |
| 1 | Everything was checked, and at least one link is broken |
| 2 | Something could not be checked |

A file that can't be read is reported as `unknown`:

```
notes/old.md: unknown: not UTF-8
```

## About this repository

mdlinks is a real tool, and also the demo of the **lean factory**: small tools that build planned work with nobody present. The first version, the
[decisions](docs/decisions/) and the plans in `docs/specs/` were written beforehand, with the help of an agent. What comes from branches named `hopper/…` is
built by hopper's workers with nobody present, checked by servo against the acceptance tests of the plan, and reviewed by another agent.

| Tool | Its job here |
|---|---|
| [jig](https://github.com/ramboz/jig/tree/v3-lean) | Guides the session that writes a plan or builds a slice |
| [servo](https://github.com/ramboz/servo/tree/v1-lean) | Checks and reviews each pull request |
| [hopper](https://github.com/ramboz/hopper/tree/v0-lean) | Picks the next slice, starts a worker and opens the pull request |
| [gauge](https://github.com/ramboz/gauge/tree/v1-lean) | Will report what was built and what it cost |

# mdlinks

Checks the local links in a folder of Markdown files: are the file and the heading that a link points to there?

```
$ python3 -m mdlinks docs
guide/install.md:12: ../setup.md: no such file
index.md:3: guide/intro.md: no such file
```

It needs Python 3.9 or newer and nothing else. To have a `mdlinks` command, run `python3 -m pip install .` in this folder.

## What it does

- It reads every `.md` and `.markdown` file in the folder and the folders below it. Folders whose name starts with a dot, and `node_modules`,
  are left out.
- It looks at links and images, `[text](file.md)` and `![text](picture.png)`. What stands in code isn't a link.
  A link may run onto the next line; the line reported is the one where its text ends.
- It also looks at targets that are kept apart from the text, on a line such as `[guide]: guide.md "The guide"`. Such a line is checked
  wherever it stands, whether or not something uses it. It may start with up to three spaces or be the start of a list item, and its title may
  run onto more lines; one that is indented more, or stands in a quote, is
  not looked at, and neither is one whose title holds a quote mark of its own kind.
- `[the guide][guide]`, `[guide][]` and images of these forms use such a line. Without one in the same file, the problem is `no such reference`.
  Letter case and the amount of space in a name don't matter. `[guide]` alone is ordinary text, and footnotes such as `[^1]` are left alone.
- A link is followed from the file it stands in. One that starts with `/` is followed from the folder you gave.
- In a link, `%` and two hex digits stand for a character: `my%20notes.md` is the file `my notes.md`, and `%23` is a `#` in the name.
- Links with a scheme, such as `https://…` and `mailto:…`, are not looked at. mdlinks never uses the network.
- The part after `#` names a heading of the file that the link points to, or of its own file if nothing stands before the `#`. If there is
  none, the problem is `no such heading`. A heading is a line that starts with one to six `#` and a space, or one
  line of text with a line of only `=` or only `-` below it. A heading of two or more lines with such a line below is not looked for.
- The anchor of a heading is made as on GitHub: the text as a reader sees it, in lower case, only its letters, digits, spaces, `-` and `_`,
  and a `-` for each space. `## Set-up & tools` is `#set-up--tools`.
- If an anchor is taken, the heading gets a number: a second `## Usage` is `#usage-1`.
- `<a id="old-name"></a>` and `<a name="old-name">` give the anchor `old-name`, in the letter case that is written there.
- A block at the very top of a file between two lines `---` holds settings, and gives no heading.
- `#` alone and `#top` are always fine. For a folder, or a file that isn't Markdown, as in `tool.py#L10`, the part after `#` isn't looked at.

## JSON

`mdlinks --json docs` prints the results as one JSON array, in the order of the plain output, and `[]` if all is well:

```
[{"path": "guide.md", "line": 3, "link": "setup.md", "problem": "no such file"}]
```

What is unknown is in the array too, and its `problem` starts with `unknown: `. For a whole file or folder that can't be read, `line` and `link`
are `null`. Letters outside ASCII are written as `\u…` escapes, which every JSON reader turns back. The exit codes are the same as without
`--json`. If the folder isn't there, or an option is wrong, nothing is printed to stdout.

## Summary

`mdlinks --summary docs` also says how much was looked at, in one line after the problems:

```
4 links in 2 files, 1 broken
```

The files are the Markdown files. The links are the links and images in them that are checked: those with a scheme and those in code don't count,
and one that is there twice counts twice. A line such as `[guide]: guide.md` counts as one, its uses don't; each use of a name without such a line
counts. What is unknown is named at the end, as in `3 links in 2 files, 0 broken, 1 link unknown, 1 file or folder unknown`. The links of a file
that can't be read are not counted.

The line goes to stderr, so stdout holds the same with and without `--summary`, also with `--json`. The exit code is the same too.

## Quiet

`mdlinks --quiet docs` prints nothing on stdout, also with `--json`, and only ends with the exit code. No problem is printed then, not even one that is
`unknown`; the exit code 2 still says that something wasn't checked. What goes to stderr stays: the line of `--summary`, and the message about a folder
that isn't there or has no Markdown files.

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

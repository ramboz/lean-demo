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
- A link is followed from the file it stands in. One that starts with `/` is followed from the folder you gave.
- `%` and two hex digits in a link stand for a character, as on GitHub: `my%20notes.md` is the file `my notes.md`.
- Links with a scheme, such as `https://…` and `mailto:…`, are not looked at. mdlinks never uses the network.
- The part after `#` has to be the anchor of a heading in the Markdown file that the link points to, or in its own file if nothing stands before the
  `#`. It may be encoded with `%`, and otherwise has to match exactly. `#` alone and `#top` are always fine. For a folder or another kind of file, such
  as `tool.py#L10`, only the file or folder has to be there.
- A heading is a line that starts with one to six `#` and a space, or one line of text with a line of only `=` or `-` below it. Its anchor is made as
  on GitHub: the text as it is shown, in lower case, with only letters, digits, `-` and `_`, and a `-` for each space. `## What's new?` has the anchor
  `whats-new`. A repeated heading gets a number: `usage`, `usage-1`, `usage-2`.
- An underlined heading is only seen after an empty line, another heading, a line of only `=` or `-`, a block of code between fences, or at the top.
  Headings of two or more underlined lines are left out on purpose.
- `<a id="old-name"></a>` and `<a name="old-name">` give the anchor `old-name`, in the letter case that is written. In code they give none.
- A block at the very top of a file between two lines `---` holds settings, and gives no anchor.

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

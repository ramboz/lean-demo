import os

import pytest

from mdlinks.cli import main


@pytest.fixture
def broken(tmp_path, capsys):
    """The lines that the command prints for a file a.md with this text."""
    def run(text):
        (tmp_path / "a.md").write_text(text, encoding="utf-8")
        main([str(tmp_path)])
        return capsys.readouterr().out.splitlines()
    return run


def missing(broken, text, *anchors):
    """Which of the anchors the text doesn't have."""
    links = " ".join(f"[x](#{a})" for a in anchors)
    return [line.split(": ")[1][1:] for line in broken(f"{text}\n\n{links}\n")]


def test_headings_of_the_same_and_of_another_file(tmp_path, broken):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub/g.md").write_text("## Install\n")
    assert broken("# Here\n[a](sub/g.md#install) [b](#here) [c](sub/g.md#here) [d](no.md#here)") == [
        "a.md:2: sub/g.md#here: no such heading", "a.md:2: no.md#here: no such file"]


def test_what_is_a_heading(broken):
    assert missing(broken, "#one\n####### Two\n    # Five\n```\n# Three\n```\n   ###### Four", "one", "two", "three", "four", "five") == [
        "one", "two", "three", "five"]


@pytest.mark.parametrize("fenced", [
    "- ```sh\n  # no\n  ```",
    "1. ~~~\n   # no\n   ~~~",
    "> ```\n> code\n> ```",
    "> - ```\n>   # no\n>   ```",
    "- ```\n  # no",  # the block ends with its list item
    "> ```\n> code",  # and with its quote
])
def test_fences_in_lists_and_quotes(broken, fenced):
    assert missing(broken, f"{fenced}\n\n## Yes", "yes", "no") == ["no"]


@pytest.mark.parametrize("commented", [
    "<!--\n## No\n-->",
    "   <!-- old:\n## No\nend -->",
    "- <!--\n  # No\n  -->",
    "> <!--\n> # No\n> -->",
    "<!--\n## No",  # never closed: it hides the rest, but for what follows here
])
def test_headings_in_a_comment(broken, commented):
    end = "" if commented.endswith("No") else "\n## Yes"
    assert missing(broken, commented + end, "no", *(["yes"] if end else [])) == ["no"]


@pytest.mark.parametrize("before", [
    "<!-- one line -->",
    "<!-->",
    "text <!--",  # inside a paragraph, which the heading ends
    "`<!--`",
    "```\n<!--\n```",
    "<!--\n```\n-->",
    "> <!--",  # the comment ends with its quote
    "- <!--",  # or with its list item
])
def test_headings_after_what_opens_no_comment(broken, before):
    assert missing(broken, f"{before}\n## Yes", "yes") == []


@pytest.mark.parametrize("heading, anchor", [
    ("## Getting started", "getting-started"),
    ("# What's new?", "whats-new"),
    ("### Set-up & tools", "set-up--tools"),
    ("## Install ##", "install"),
    ("## C#", "c"),
    ("## Über uns", "über-uns"),
    ("## The `max_size` option", "the-max_size-option"),
    ("## See [the **guide**](guide.md)", "see-the-guide"),
    ("## A [b](b_(c).md) d", "a-b-d"),
    ("## A [b][ref] d", "a-b-d"),
    ("## [![badge](b.png)](x.md) Name", "-name"),
    ("## _Very_ __important__ max_size_", "very-important-max_size_"),
    ("## `_init_` and `<T>` &amp;", "_init_-and-t-"),
    ("## `[a](b)`", "ab"),
    (r"## \_x\_ \<y>", "_x_-y"),
    ("## The <sub>small</sub> <!-- no -->one", "the-small-one"),
])
def test_the_anchor_is_what_a_reader_sees(tmp_path, broken, heading, anchor):
    for name in ("guide.md", "b_(c).md", "b.png", "x.md"):
        (tmp_path / name).write_text("")
    assert missing(broken, heading, anchor) == []


def test_encoded_or_exact(broken):
    assert missing(broken, "# Über\n# Install", "%C3%BCber", "Install") == ["Install"]


def test_only_markdown_has_headings(tmp_path, broken):
    (tmp_path / "tool.py").write_text("")
    (tmp_path / "d.md").mkdir()
    (tmp_path / "B.MARKDOWN").write_text("")
    assert broken("[a](#) [b](#top) [c](tool.py#L10) [d](d.md#x) [e](B.MARKDOWN#x)") == ["a.md:1: B.MARKDOWN#x: no such heading"]


def test_a_target_that_is_not_utf_8_is_unknown(tmp_path, broken):
    (tmp_path / "old.md").write_bytes(b"# caf\xe9")
    assert broken("[x](old.md#x) [f](old.md)") == ["a.md:1: old.md#x: unknown: not UTF-8", "old.md: unknown: not UTF-8"]


@pytest.mark.skipif(not hasattr(os, "getuid") or os.getuid() == 0, reason="root can read everything")
def test_a_closed_target_is_unknown(tmp_path, broken):
    (tmp_path / "c.md").write_text("# x")
    (tmp_path / "c.md").chmod(0)
    assert broken("[x](c.md#x)") == ["a.md:1: c.md#x: unknown: Permission denied", "c.md: unknown: Permission denied"]

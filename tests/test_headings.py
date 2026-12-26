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
    ("## A [b][ref] d\n\n[ref]: x.md", "a-b-d"),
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


@pytest.mark.parametrize("text, anchors", [
    ("## Usage\n## Usage\n## Usage", ["usage", "usage-1", "usage-2"]),
    ("## Usage\n## Usage 1\n## Usage", ["usage", "usage-1", "usage-2"]),
    ("## Usage\n## Usage\n## Usage 1", ["usage", "usage-1", "usage-1-1"]),
])
def test_repeated_headings_are_numbered(broken, text, anchors):
    assert missing(broken, text, *anchors, "usage-3") == ["usage-3"]


@pytest.mark.parametrize("before", [
    "", "\n", "# H\n", "H\n===\n", "---\n", "```\ncode\n```\n", "~~~\n~~~\n", "> ```\n> code\n> ```\n", "- ```\n  code\n  ```\n",
])
def test_underlined_headings(broken, before):
    assert missing(broken, f"{before}The guide\n===", "the-guide") == []
    assert missing(broken, f"{before}The guide\n  -  ", "the-guide") == []


@pytest.mark.parametrize("text", [
    "One\nTwo\n---",
    "- Two\n---", "1. Two\n---", "> Two\n---",
    "<!--\n-->\nTwo\n---",
    "Two\n\n---", "Two\n- - -", "Two\n    ---",
    "```\nTwo\n---\n```",
    "<!--\nTwo\n---\n-->",
])
def test_what_is_no_underlined_heading(broken, text):
    assert missing(broken, text, "two", "one-two", "-two", "1-two") == ["two", "one-two", "-two", "1-two"]


def test_underlined_headings_are_counted_in_order(broken):
    text = "Usage\n-----\n## Usage\n\nUsage\n===\n\nC #\n==="
    assert missing(broken, text, "usage", "usage-1", "usage-2", "c-") == []
    assert missing(broken, "#tag\n===\n## \n---", "tag") == []


def test_settings_at_the_top(broken):
    assert missing(broken, "---\ntitle: Guide\n# no\n---\nReal\n===\n## Yes", "title-guide", "no", "real", "yes") == [
        "title-guide", "no"]


def test_no_settings_below_the_top_or_without_an_end(broken):
    assert missing(broken, "\n---\n\ntitle\n---", "title") == []
    assert missing(broken, "---\n\n## Yes", "yes") == []


@pytest.mark.parametrize("tag", [
    '<a id="Old-name"></a>', '<a name="Old-name">', "text <a class='x' id='Old-name'/>", "<A HREF=x NAME=Old-name>",
    '## <a name="Old-name"></a>Title', '- <a id="Old-name"></a>',
])
def test_anchors_by_hand(broken, tag):
    assert missing(broken, tag, "Old-name", "old-name") == ["old-name"]


@pytest.mark.parametrize("tag", [
    '`<a id="x">`', '```\n<a id="x">\n```', '<!-- <a id="x"> -->', '<!--\n<a id="x">\n-->', r'\<a id="x">',
    '<a data-id="x">', '<a title="the id=x">', '<abbr id="x">', '---\nk: <a id="x">\n---',
])
def test_what_gives_no_anchor(broken, tag):
    assert missing(broken, tag, "x") == ["x"]


def test_an_anchor_by_hand_does_not_number_a_heading(broken):
    assert missing(broken, '<a id="usage"></a>\n## Usage', "usage", "usage-1") == ["usage-1"]


@pytest.mark.parametrize("comment", ["<!--\n```\n-->", "<!--\n~~~\n-->", "> <!--\n> ```\n> -->"])
def test_a_fence_in_a_comment_opens_no_block_of_code(broken, comment):
    # The links stand above: after a fence line, even one in a comment, no links are looked for.
    text = f"[x](#one) [x](#two) [x](#one-two)\n\n{comment}\nOne\nTwo\n---\n"
    assert [line.split(": ")[1] for line in broken(text)] == ["#one", "#two", "#one-two"]


@pytest.mark.parametrize("comment", ["<!--\n# no\n-->", "<!--\nno\n# no -->", "<!--\nno\n--- -->"])
def test_the_end_of_a_comment_is_nothing_that_a_heading_may_follow(broken, comment):
    assert missing(broken, comment + "\nTwo\n---", "two") == ["two"]


def test_an_underlined_heading_after_a_block_of_code_that_holds_a_comment(broken):
    assert missing(broken, "```\n<!--\n```\nTwo\n---", "two") == []


@pytest.mark.parametrize("start", ["*\t", "-\t", "+\t", "1.\t", "2)\t", " \t-\t", ">\t", "> -\t", "-\t-\t"])
def test_a_list_or_quote_with_a_tab_starts_no_underlined_heading(broken, start):
    anchors = ["two", "-two", "1-two", "1two", "2two", "--two"]
    assert missing(broken, f"{start}Two\n---", *anchors) == anchors


@pytest.mark.parametrize("item, anchor", [("1.", "1"), ("2)", "2"), ("- 1.", "--1"), ("1. ", "1"), ("1.\t", "1")])
def test_an_empty_list_item_is_no_underlined_heading(broken, item, anchor):
    assert missing(broken, f"{item}\n---", anchor) == [anchor]


@pytest.mark.parametrize("text, anchor", [("1.5 is out", "15-is-out"), ("-v", "-v"), ("*Two* it is", "two-it-is"), ("2020", "2020")])
def test_what_only_looks_like_a_list_may_be_underlined(broken, text, anchor):
    assert missing(broken, f"{text}\n---", anchor) == []


@pytest.mark.parametrize("start", ["-\t", "1.\t", ">\t-\t"])
def test_a_fence_after_a_tab_in_a_list_holds_code(broken, start):
    more = ">\t\t" if ">" in start else "\t"
    text = f'{start}```\n{more}<a id="x"></a> [x](no.md)\n{more}```\n\nYes\n---'
    assert missing(broken, text, "x", "yes") == ["x"]

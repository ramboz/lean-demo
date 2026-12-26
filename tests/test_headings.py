"""Links to headings."""
import os

import pytest

from mdlinks.cli import main
from mdlinks.links import anchors, find


@pytest.fixture
def run(tmp_path, capsys):
    """The exit code and the lines for a folder with these files."""
    def run(files):
        for name, text in files.items():
            (tmp_path / name).write_text(text, encoding="utf-8")
        code = main([str(tmp_path)])
        return code, capsys.readouterr().out.splitlines()
    return run


def test_in_its_own_file_and_in_another(run):
    text = "# Index\n[a](g.md#install) [b](#index)\n[c](g.md#no) [d](#no) [e](gone.md#install)\n"
    assert run({"index.md": text, "g.md": "## Install\n"}) == (1, [
        "index.md:3: g.md#no: no such heading", "index.md:3: #no: no such heading", "index.md:3: gone.md#install: no such file"])


@pytest.mark.parametrize("text", ["#no", "####### no", "    # no", "```sh\n# no\n```", "~~~\n# no\n~~~"])
def test_what_is_no_heading(text):
    assert anchors(text) == set()


@pytest.mark.parametrize("heading, anchor", [
    ("# Getting started", "getting-started"),
    ("   ###### Four", "four"),
    ("# What's new?", "whats-new"),
    ("### Set-up & tools", "set-up--tools"),
    ("## Install ##", "install"),
    ("## C#", "c"),
    ("## Über uns", "über-uns"),
    ("## Über", "über"),
    ("## The `max_size` option", "the-max_size-option"),
    ("## See [the **guide**](guide.md)", "see-the-guide"),
    ("## See [the guide][g]\n[g]: guide.md", "see-the-guide"),
    ("## Not [a][reference]", "not-areference"),
    ("## ![logo](a_b.png) Title", "-title"),
    ("## _Very_ __bold__ max_size", "very-bold-max_size"),
    ("## \\_kept\\_", "_kept_"),
    ("## `_x_` and `<b>` and `[a](b)`", "_x_-and-b-and-ab"),
    ("## Press <kbd>Ctrl</kbd> <!-- no -->now", "press-ctrl-now"),
    ("## A &amp; B &lt;C&gt;", "a--b-c"),
    ("## <https://a.org>", "httpsaorg"),
])
def test_anchors(heading, anchor):
    assert anchors(heading) == {anchor}


def test_encoded_or_exact(run):
    text = "# Über uns\n# Install\n[a](#%C3%BCber-uns)\n[b](#Install)\n[c](#%FF)\n"
    assert run({"a.md": text}) == (1, ["a.md:4: #Install: no such heading", "a.md:5: #%FF: no such heading"])


def test_only_the_file_has_to_be_there(tmp_path, run):
    (tmp_path / "folder.md").mkdir()
    text = "[a](#) [b](#top) [c](b.md#top) [d](t.py#L10) [e](folder.md#x) [f](.#x)"
    assert run({"a.md": text, "b.md": "", "t.py": ""}) == (0, [])


def test_a_target_that_is_not_utf_8_is_unknown(tmp_path, run):
    (tmp_path / "old.md").write_bytes(b"# caf\xe9")
    assert run({"a.md": "[x](old.md#caf) [t](old.md#top) [y](old.md)"}) == (2, [
        "a.md:1: old.md#caf: unknown: not UTF-8", "old.md: unknown: not UTF-8"])


@pytest.mark.skipif(not hasattr(os, "getuid") or os.getuid() == 0, reason="root can read everything")
def test_a_closed_target_is_unknown(tmp_path, run):
    (tmp_path / "shut.md").touch(mode=0)
    assert run({"a.md": "[x](shut.md#x)"}) == (2, [
        "a.md:1: shut.md#x: unknown: Permission denied", "shut.md: unknown: Permission denied"])


@pytest.mark.parametrize(
    "block",
    [
        "- ```sh\n  make\n  ```\n",
        "* ~~~\n  make\n  ~~~\n",
        "1. ```\n   make\n   ```\n",
        "10) ```\n    make\n    ```\n",
        "- - ```\n    make\n    ```\n",
        "- a\n    - ```\n      make\n      ```\n",
        "- ```\n  make\n\n  more\n     ```\n",
        "- ```\n  never closed\n",
    ],
)
def test_a_fence_on_the_line_of_a_list_item(block):
    assert anchors(block + "\n## Install\n") == {"install"}


def test_what_is_in_a_fence_of_a_list_item_is_code():
    text = "- ```sh\n  # comment\n  - ```\n      ```\n  [x](gone.md)\n  ```\n[y](there.md)\n"
    assert anchors(text) == set()
    assert list(find(text)) == [(7, "there.md")]


@pytest.mark.parametrize("text, found", [
    ("## Usage\n## Usage\n## Usage\n", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage 1\n## Usage\n", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage\n## Usage 1\n", {"usage", "usage-1", "usage-1-1"}),
    ("Usage\n===\n## Usage 1\nUsage\n---\n", {"usage", "usage-1", "usage-2"}),
    ('<a id="usage"></a>\n\n## Usage\n', {"usage"}),
])
def test_a_repeated_heading_has_a_number(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("before", [
    "", "Text.\n\n", "# One\n", "One\n===\n", "Text.\n\n---\n", "```\ncode\n```\n", "- ```\n  code\n", "> ```\n> code\n> ```\n"])
@pytest.mark.parametrize("line", ["=", "---", "   -----  "])
def test_an_underlined_heading(before, line):
    assert anchors(f"{before}The *guide* #\n{line}\nText.\n") - {"one"} == {"the-guide-"}


@pytest.mark.parametrize("text", [
    "Text.\n\n---\n", "---\n---\n---\n", "One\nTwo\n---\n", "One\nTwo\nThree\n===\n",
    "- One\n---\n", "* One\n---\n", "+ One\n---\n", "1. One\n---\n", "2) One\n---\n", "- One\nTwo\n---\n",
    "> One\n---\n", "> One\nTwo\n---\n", "___\n---\n",
    "One\n- - -\n", "One\n--=\n", "One\n    ---\n", "    One\n---\n", "One\n```\n```\n---\n", "```\nOne\n---\n```\n",
])
def test_what_is_no_underlined_heading(text):
    assert anchors(text) == set()


def test_a_hash_heading_above_a_rule_counts_once():
    assert anchors("# One\n---\n") == {"one"}


def test_an_underlined_heading_in_a_list_item():
    assert anchors("1.  a\n\n    One\n    ---\n") == {"one"}


@pytest.mark.parametrize("text, found", [
    ("---\ntitle: Guide\n---\n# One\n", {"one"}),
    ("---\ntitle: Guide\n---\nOne\n===\n", {"one"}),
    ("--- \n# comment\n\ntext: |\n  ```\n  <a id=\"x\">\n---\n# One\n", {"one"}),
    ("---\n---\n# One\n", {"one"}),
    ("---\n# One\n", {"one"}),  # never closed, so a rule
    ("\n---\nOne\n---\n", {"one"}),  # not at the very top
])
def test_settings_at_the_top(text, found):
    assert anchors(text) == found


def test_links_in_the_settings_are_still_followed():
    assert list(find("---\nsee: '[x](x.md)'\n---\n")) == [(2, "x.md")]


@pytest.mark.parametrize("text, found", [
    ('<a id="old-name"></a>', {"old-name"}),
    ('Text <a name="Old">here</a> <A class="b" ID=\'c\'/>', {"Old", "c"}),
    ('<a href="x>y" id=one name="two">', {"one", "two"}),
    ('## <a id="x"></a>One', {"x", "one"}),
    ('<a id="a&amp;b">', {"a&b"}),
    ('`<` <a id="x"> `>`', {"x"}),
])
def test_an_anchor_by_hand(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("text", [
    '`<a id="x">`', '``a ` <a id="x">``', '```\n<a id="x">\n```', '- ```\n  <a id="x">\n  ```',
    '> ```html\n> <a id="x">\n> ```', '> - ```\n>   <a id="x">\n>   ```', '- > ```\n  > <a id="x">\n  > ```',
    '10. a\n\n    ```html\n    <a id="x">\n    ```', '- a\n  - b\n\n     ```\n    <a id="x">\n     ```',
    '\\<a id="x">', '<!-- <a id="x"> -->', '<abbr id="x">', '<a data-id="x">', '<a title=" id=\'x\'">',
])
def test_what_is_no_anchor_by_hand(text):
    assert anchors(text) == set()


@pytest.mark.parametrize("block", [
    "> ```\n> # no\n> ```\n", "> ```\n> never closed\n", "> ~~~\n>\n> no\n", "    ```\n    # no\n    ```\n",
    "    ```\n    never closed\n", "- > ```\n  > never closed\n",
])
def test_code_in_a_quote_or_deep_in_a_list_ends_with_it(block):
    assert anchors(block + "## One\n") == {"one"}
    assert list(find(block + "[x](x.md)\n")) == [(block.count("\n") + 1, "x.md")]


@pytest.mark.parametrize("text, line", [
    ("- a\n  - b\n\n    ```\n    never closed\n  - [x](x.md)\n", 6),
    ("- a\n  - b\n\n    ```\n    never closed\n  [x](x.md)\n", 6),
    ("- a\n  - b\n\n       ```\n    [y](y.md)\n   [x](x.md)\n", 6),
    ("> - a\n>   - b\n>\n>     ```\n>     never closed\n>   - [x](x.md)\n", 6),
    ("10. a\nlazy\n\n    ```\n    [y](y.md)\n\n    ```\n[x](x.md)\n", 8),
    ("10. a\nlazy\n    ```\n    [y](y.md)\n   [x](x.md)\n", 5),
    ("10.\n    ```\n    [y](y.md)\n   [x](x.md)\n", 4),
    ("- a\n\nText.\n\n    ```\n    [x](x.md)\n", 6),  # in no list, so only indented
    ("* * *\n\n    ```\n    [x](x.md)\n", 4),
    ("One\n-\n\n    ```\n    [x](x.md)\n", 5),
])
def test_a_fence_ends_with_the_list_item_that_it_is_in(text, line):
    assert list(find(text)) == [(line, "x.md")]


@pytest.mark.parametrize("text, found", [
    ('<!--\n<a id="old"></a>\n-->\n', set()),
    ('<!-- a\n\n<a id="old"></a>\n\n# Old\n\nOld\n---\n--> <a id="x">\n# One\n', {"x", "one"}),
    ('<!--\n```\n-->\n# One\n', {"one"}),
    ('```\n<!--\n```\n# One\n', {"one"}),
    ('- <!--\n  <a id="old">\n\n# One\n', {"one"}),  # ends with the item
    ('> <!--\n> <a id="old">\n> -->\n> <a id="x">\n', {"x"}),
    ('<!--\n<a id="old">\n', set()),  # never closed
    ('Text <!-- a\n<a id="old">\n--> <a id="x">\n', {"x"}),
    ('Text <!-- a\n\n<a id="x">\n\n-->\n', {"x"}),  # a comment inside a text ends with it, so this is none
    ('`<!--`\n<a id="x">\n`-->`\n', {"x"}),
    ('<!-- a -->\n<a id="x">\n<!-- b -->\n', {"x"}),
    ('Text `a\n<a id="old">` b\n', set()),
    ('A ` mark\n\n<a id="x">\n\nA ` mark\n', {"x"}),
    ('- A ` mark\n- <a id="x">\n- A ` mark\n', {"x"}),
    ('Text <a\n  class="b"\n  id="x">here</a>\n', {"x"}),
    ('> Text <a\n> id="x">here</a>\n', {"x"}),
])
def test_comments_and_tags_over_several_lines(text, found):
    assert anchors(text) == found


def test_links_in_a_comment_are_still_followed():
    assert list(find("<!--\n[x](x.md)\n-->\n")) == [(2, "x.md")]

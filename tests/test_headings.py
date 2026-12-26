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
    ("## Usage\n## Usage\n## Usage", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage 1\n## Usage", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage\n## Usage 1", {"usage", "usage-1", "usage-1-1"}),
])
def test_repeated_headings_are_numbered(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("text, found", [
    ("Title\n=", {"title"}),
    ("Title\n  ---  ", {"title"}),
    ("a\n\nTitle ##\n---", {"title-"}),
    ("# A\nB\n---", {"a", "b"}),
    ("A\n===\nB\n---", {"a", "b"}),
    ("```\n```\nTitle\n---", {"title"}),
    ("Title\n---\n## Title\nTitle\n===", {"title", "title-1", "title-2"}),
    ("One\nTwo\n---", set()),
    ("One\nTwo\nThree\n===", set()),
    ("- item\n---", set()),
    ("1. item\n---", set()),
    ("> quote\n---", set()),
    ("- item\nlazy\n---", set()),
    ("***\n---", set()),
    ("[g]: guide.md\n---", set()),
    ("    code\n---", set()),
    ("Title\n\n---", set()),
    ("Title\n- - -", set()),
    ("Title\n```\n```\n---", set()),
    ("```\nTitle\n---\n```", set()),
])
def test_underlined_headings(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("text, found", [
    ("---\ntitle: Guide\n---\n", set()),
    ("---\n# comment\n```\n<a id='x'>\n---\n# Real", {"real"}),
    ("---\n---\nTitle\n---", {"title"}),
    ("\n---\ntitle: Guide\n---", {"title-guide"}),
    ("---\n# Not closed", {"not-closed"}),
])
def test_settings_at_the_top(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("text, found", [
    ('<a id="Old-Name"></a>', {"Old-Name"}),
    ("- see <A class='c' NAME='n'>x</A>", {"n"}),
    ('## <a name="old"></a>New', {"old", "new"}),
    ('<a id="usage"></a>\n## Usage', {"usage"}),
    ('```\n<a id="x"></a>\n```\n`<a name="y">`', set()),
    ('<!-- <a id="x"> --> \\<a id="y">', set()),
    ('<abbr id="x"> <a data-id="y" title="id=\'z\'">', set()),
])
def test_anchors_by_hand(text, found):
    assert anchors(text) == found


@pytest.mark.parametrize("text", [
    '> ```html\n> <a id="x"></a>\n> ```',
    '> > ~~~\n> > <a id="x"></a>\n> > ~~~',
    '- item\n\n    ```\n    <a id="x"></a>\n    ```',
    '- item\nlazy\n\n    ```\n    <a id="x"></a>\n    ```',
    '10. item\n\n    ```\n    <a id="x"></a>\n    ```',
    '- > ```\n  > <a id="x"></a>\n  > ```',
    '> - item\n>\n>     ```\n>     <a id="x"></a>\n>     ```',
    '<!--\n<a id="x"></a>\n-->',
    '<!--\n\n## X\n\n-->',
    'a <!--\n<a id="x"> --> b',
    '<!--\n<a id="x"></a>',
    'a `code\n<a id="x"> code`',
])
def test_in_code_or_a_comment_over_lines_there_is_no_anchor(text):
    assert anchors(text) == set()


@pytest.mark.parametrize("text", [
    '<a\nid="y"></a>',
    '<a id=\n"y"\n></a>',
    '> <a\n> id="y"></a>',
    '> ```\n> code\n<a id="y">',
    '- ```\n  code\n<a id="y">',
    '    ```\n<a id="y">',
    'text\n\n    ```\n<a id="y">',
    '* * *\n\n    ```\n<a id="y">',
    '`<!--`\n<a id="y">\n`-->`',
    'a <!-- never closed\n<a id="y">',
    '<!-->\n<a id="y">',
    '<!--\n```\n-->\n<a id="y">',
])
def test_an_anchor_beside_code_and_comments(text):
    assert anchors(text) == {"y"}


def test_links_in_a_quoted_fence_are_code():
    assert list(find("> ```\n> [x](gone.md)\n> ```\n[y](there.md)")) == [(4, "there.md")]


@pytest.mark.parametrize("text, found", [
    ("- item\n\n  Text\n---", set()),
    ("- item\n\n  Text\n===", set()),
    ("- item\n\n  Text\n  ---", {"text"}),
    ("10. item\n\n    Text\n    ---", {"text"}),
    ("- item\n\n      code\n  ---", set()),
])
def test_underlined_text_in_a_list_item(text, found):
    assert anchors(text) == found

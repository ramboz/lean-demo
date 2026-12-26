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


@pytest.mark.parametrize("text, expected", [
    ("## Usage\n## Usage\n## Usage\n", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage 1\n## Usage\n", {"usage", "usage-1", "usage-2"}),
    ("## Usage\n## Usage\n## Usage 1\n", {"usage", "usage-1", "usage-1-1"}),
])
def test_repeated_headings(text, expected):
    assert anchors(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("Title\n=====\n", {"title"}),
    ("\n   Title\n-  \n", {"title"}),
    ("# A\nB\n---\nC\n===\n", {"a", "b", "c"}),
    ("\n---\nB\n---\n", {"b"}),
    ("```\nx\n```\nB\n---\n", {"b"}),
    ("A\n---\n# A\nA\n===\n", {"a", "a-1", "a-2"}),
    ("About C #\n---\n", {"about-c-"}),
    ("Text\n\n---\n", set()),
    ("One\nTwo\n---\n", set()),
    ("One\nTwo\n===\n", set()),
    ("- item\n---\n", set()),
    ("1. item\n---\n", set()),
    ("> quote\n---\n", set()),
    ("___\n---\n", set()),
    ("[a]: b.md\n---\n", set()),
    ("    code\n---\n", set()),
    ("Text\n```\n```\n---\n", set()),
    ("Text\n- - -\n", set()),
])
def test_underlined_headings(text, expected):
    assert anchors(text) == expected


@pytest.mark.parametrize("text, expected", [
    ("---\ntitle: Guide\n---\n", set()),
    ("---\n# comment\n```\n<a id='x'></a>\n---\n# A\n", {"a"}),
    ("---\nB\n---\n", set()),
    ("---\n\n# A\n", {"a"}),
    ("\n---\ntitle: Guide\n---\n", {"title-guide"}),
])
def test_settings_at_the_top(text, expected):
    assert anchors(text) == expected


@pytest.mark.parametrize("text, expected", [
    ('<a id="Old-Name"></a>', {"Old-Name"}),
    ("<A NAME='n'>x</A> <a href=\"x.md\" id=bare>", {"n", "bare"}),
    ('- item\n\n    <a id="in-list"></a>\n', {"in-list"}),
    ('Text\n    <a id="goes-on"></a>\n', {"goes-on"}),
    ('a ` b\n\n<a id="x"></a> `\n', {"x"}),
    ('<a data-id="no"></a> <abbr id="no">', set()),
    ('`<a id="no">` \\<a id="no">', set()),
    ('`\n<a id="no">\n`\n', set()),
    ('```\n<a id="no">\n```\n', set()),
    ('Text\n\n    <a id="no"></a>\n\n\t<a id="no">\n', set()),
    ('<!--\n\n<a id="no"></a>\n-->', set()),
])
def test_anchors_by_hand(text, expected):
    assert anchors(text) == expected


@pytest.mark.parametrize("text", [
    # A block that ends a list without an empty line before it.
    '- item\n## Example\n\n    <a id="no"></a>\n',
    '- item\n~~~\n~~~\n\n    <a id="no"></a>\n',
    '- item\n***\n\n    <a id="no"></a>\n',
    '- item\n> quote\n\n    <a id="no"></a>\n',
    # Code right after a rule or an underlined heading.
    'Title\n===\n    <a id="no"></a>\n',
    '***\n    <a id="no"></a>\n',
    # Code in a block quote.
    '> ~~~\n> <a id="no"></a>\n> ~~~\n',
    '> ```\n> <a id="no"></a>\n',
    '>     <a id="no"></a>\n',
    '> > ~~~\n> > <a id="no"></a>\n',
    '- > ~~~\n  > <a id="no"></a>\n',
    '- item\n\n  > ~~~\n  > <a id="no"></a>\n',
    '> ~~~\n> ~~~\n    <a id="no"></a>\n',
])
def test_no_anchor_from_code_after_blocks_or_in_quotes(text):
    assert "no" not in anchors(text)


@pytest.mark.parametrize("text", [
    '> <a id="yes"></a>\n',
    '> ~~~\n> code\n> ~~~\n> <a id="yes"></a>\n',
    '> ~~~\n<a id="yes"></a>\n',
    '> quote\n    <a id="yes"></a>\n',
    '- item\n  ## Sub\n\n    <a id="yes"></a>\n',
    '- item\n===\n\n    <a id="yes"></a>\n',
])
def test_anchor_next_to_quotes_and_in_lists(text):
    assert "yes" in anchors(text)


def test_quotes_nested_very_deeply():
    assert anchors(">" * 5000 + ' text\n\n<a id="yes"></a>\n') == {"yes"}

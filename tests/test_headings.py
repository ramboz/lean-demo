"""Links to headings."""
import os

import pytest

from mdlinks.cli import main
from mdlinks.links import anchors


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

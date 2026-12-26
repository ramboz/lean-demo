"""Links with the target on a line of its own, elsewhere in the file."""
import json

import pytest

from mdlinks.cli import main
from mdlinks.links import anchors, find


@pytest.fixture
def lines(tmp_path, capsys):
    """What the command prints for a text, in a folder with a `guide.md` and a `my guide.md`."""
    def run(text, *options):
        for name, content in (("guide", ""), ("my guide", ""), ("index", text)):
            (tmp_path / f"{name}.md").write_text(content, encoding="utf-8")
        main([*options, str(tmp_path)])
        return capsys.readouterr().out.splitlines()
    return run


def test_a_target_is_checked_once_on_its_own_line(lines):
    text = "[g]: gone.md\n[a][g] [b][g]\n[late]: late.md\n\n# H\n[h]: guide.md#no\n[w]: https://example.com\n"
    assert lines(text) == [
        "index.md:1: gone.md: no such file", "index.md:3: late.md: no such file",
        "index.md:6: guide.md#no: no such heading"]


@pytest.mark.parametrize("line", [
    "[g]: x.md", "   [g]: x.md", "[g]:x.md", "[g]: <x.md>", '[g]: x.md "T"', "[g]: x.md 'T'  ", "[g]: <x.md> (T)",
    "[g]:\tx.md\t\"It's\"", '[g]: x.md "see [b][nope]"', '[g]: x.md "a title\nover [two][lines]"', "[g]: x.md\n  'T'",
    "[`g`]: x.md", "[a\\]b]: x.md", "- a\n\n  [g]: x.md",
])
def test_lines_that_give_a_target(line):
    assert [link for _, link in find(line + "\n")] == ["x.md"]


@pytest.mark.parametrize("line", [
    "- [g]: x.md", "* [g]: <x.md> 'T'", "   + [g]: x.md", "1. [g]: x.md", "12)   [g]: x.md", "- - [g]: x.md", "-\t[g]: x.md\t'T'",
    "- [g]:\n  x.md", "- a\n- [g]: x.md\n- b", "- a\n  - [g]: x.md", "- [g]: x.md\n  [a][g]",
])
def test_a_target_at_the_start_of_a_list_item(line):
    assert [link for _, link in find(line + "\n\n[a][g]\n")] == ["x.md"]
    assert anchors(line + "\n\n# See [a][g]\n") == {"see-a"}


def test_targets_in_a_list_are_checked(lines):
    assert lines("- [g]: gone.md\n  [h]: late.md\n- [i]: guide.md\n- [j]: no.md\n\n[a][g] [a][h] [a][i] [a][j]\n") == [
        "index.md:1: gone.md: no such file", "index.md:2: late.md: no such file", "index.md:4: no.md: no such file"]


def test_the_target_on_the_next_line():
    assert list(find("[g]:\n  x.md\n\n[a][g]\n")) == [(2, "x.md")]


@pytest.mark.parametrize("line", [
    "    [g]: x.md", "\t[g]: x.md", "> [g]: x.md", "[g]: x.md and more", '[g]: x.md "a \\" b"', "\\[g]: x.md", "[ ]: x.md",
    "[g]: <x.md", "[g]:\n\nx.md", "-     [g]: x.md", "-[g]: x.md", "- > [g]: x.md", "> - [g]: x.md", "- a [g]: x.md", "    - [g]: x.md",
])
def test_lines_that_give_none(line):
    assert list(find(line + "\n")) == []
    assert list(find(line + "\n\n[a][g]\n"))[-1][1] == "[g]"


def test_a_name_without_a_target(lines):
    text = "[a][nope] ![b][nope] [nope][] [c](c.md) [`x`][]\n[![i][img]][The  Link]\n[a [b] c][in]\n"
    assert lines(text) == [
        *["index.md:1: [nope]: no such reference"] * 3, "index.md:1: c.md: no such file",
        "index.md:1: [`x`]: no such reference", "index.md:2: [img]: no such reference",
        "index.md:2: [The  Link]: no such reference", "index.md:3: [in]: no such reference"]


def test_a_use_over_two_lines(lines):
    assert lines("[a long\ntext][nope] and [a][no\n  pe], [col\nlapsed][]\n\n> [a][no\n> way]\n") == [
        "index.md:2: [nope]: no such reference", "index.md:2: [no pe]: no such reference",
        "index.md:3: [col lapsed]: no such reference", "index.md:6: [no way]: no such reference"]


def test_as_json(lines):
    assert json.loads(lines("[a][nope]", "--json")[0]) == [
        {"path": "index.md", "line": 1, "link": "[nope]", "problem": "no such reference"}]


def test_names_are_compared_loosely():
    text = "[x][The  Guide] [x][ the\nguide ] [THE GUIDE][] [x][STRASSE] [`G`][]\n\n[the guide]: a\n[Straße]: b\n[`g`]: c\n"
    assert [link for _, link in find(text)] == ["a", "b", "c"]
    assert anchors("# See [x][The  Guide]\n\n[the guide]: guide.md\n") == {"see-x"}


@pytest.mark.parametrize("text", [
    "[nope]", "[nope] [nope]", "a[^1] [text][^1] [^1][^2] [^1][nope]\n\n[^1]: See there\n[^2]: gone.md",
    "\\[a][nope]", "[a\\][nope]", "a][nope]", "a[][]", "[a][ ]", "[a]\n[nope]", "[a\n\nb][nope]", "[a][nope](guide.md)",
    "[a](guide.md)[nope]", '[a](guide.md "[b][c]")', "<https://x.org/a[0][1]>", "https://x.org/?f[name][]=a",
    '<a title="a[0][1]">',
])
def test_ordinary_text(lines, text):
    assert lines(text) == []


def test_a_footnote_may_hold_links():
    assert list(find("[^1]: See [a][nope]\n[^2]: [b](b.md)\n")) == [(1, "[nope]"), (2, "b.md")]


@pytest.mark.parametrize("text", [
    "`a[0][1]`", "``a[0]` [b][c]``", "`a[0][1]\n[g]: gone.md\nb`", "```\n[a][b]\n[c]: gone.md\n```", "- ~~~\n  [c]: gone.md\n  ~~~",
])
def test_code(text):
    assert list(find(text + "\n")) == []


def test_a_target_in_code_is_none():
    assert list(find("[a][g]\n\n```\n[g]: guide.md\n```\n")) == [(1, "[g]")]


def test_a_backtick_that_starts_no_code():
    assert list(find("\\`[a][nope]\\`\n")) == [(1, "[nope]")]

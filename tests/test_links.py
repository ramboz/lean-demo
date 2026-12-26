import pytest

from mdlinks.cli import main
from mdlinks.links import find


@pytest.fixture
def links(tmp_path, capsys):
    """The links that the command finds in a text, with their lines. None of the files is there, so each is reported."""
    def run(text):
        (tmp_path / "index.md").write_text(text, encoding="utf-8")
        main([str(tmp_path)])
        found = [x.split(": ") for x in capsys.readouterr().out.splitlines()]
        return [(int(where.split(":")[1]), link) for where, link, _ in found]
    return run


def test_links_and_images(links):
    assert links("[a](a.md) and ![b](img/b.png)") == [(1, "a.md"), (1, "img/b.png")]


def test_a_picture_that_is_a_link(links):
    assert links("[![b](b.png)](a.md)") == [(1, "b.png"), (1, "a.md")]


def test_titles_brackets_and_angle_brackets(links):
    assert links('[a](a.md "A title")\n[b](b_(old).md)\n[c](<my notes.md>)') == [(1, "a.md"), (2, "b_(old).md"), (3, "my notes.md")]


def test_code_holds_no_links(links):
    text = "`[a](a.md)`\n\n```md\n[b](b.md)\n```\n~~~\n[c](c.md)\n```\n~~~\n[d](d.md)\n"
    assert links(text) == [(10, "d.md")]


def found(text):
    return [(line, str(link), type(link).__name__ == "NoReference") for line, link in find(text)]


def test_a_line_with_a_target_is_a_link_where_it_stands():
    text = '[a][g]\n\n   [g]: <my g.md> "T"\n[h]: h.md \'T\'\n[i]: i(1).md (T)\n[unused]:\n  u.md\n'
    assert found(text) == [(3, "my g.md", False), (4, "h.md", False), (5, "i(1).md", False), (6, "u.md", False)]


def test_lines_that_give_no_target():
    text = '    [a]: a.md\n> [b]: b.md\n[c]: two words\n[d]: d.md "a \\" b"\n[^1]: There\n[ ]: e.md\n'
    assert found(text) == []


def test_a_use_without_a_target():
    text = "[the guide][Nope] and ![plan][gone]\n[nope][]\n"
    assert found(text) == [(1, "[Nope]", True), (1, "[gone]", True), (2, "[nope]", True)]


def test_links_and_uses_stay_in_the_order_of_the_line():
    assert found("[a][x] [b](b.md) [![i][y]](c.md)") == [
        (1, "[x]", True), (1, "b.md", False), (1, "[y]", True), (1, "c.md", False)]


def test_names_are_compared_without_case_and_amount_of_space():
    assert found("[x][The \t Guide] [`A  b`][]\n\n[the guide]: g.md\n[`a b`]: c.md\n") == [
        (3, "g.md", False), (4, "c.md", False)]


def test_a_text_that_began_on_the_line_before():
    assert found("see [the long\nguide][nope]") == [(2, "[nope]", True)]


def test_brackets_that_are_ordinary_text():
    text = ("[nope] [^1] [text][^1] [^1][nope] a[^1][]\n"
            "\\[a][b] \\[c\\]\\[d\\] [e][ ]\n"
            "`a[0][1]` <https://x.org/?f[a][b]=1> https://x.org/?f[a][b]=1 [w](https://x.org/a[0][1])\n"
            "```\n[a][b]\n[c]: gone.md\n```\n")
    assert found(text) == [(3, "https://x.org/a[0][1]", False)]


def test_a_use_after_a_web_address_in_its_text():
    assert found("[see https://x.org][nope]") == [(1, "[nope]", True)]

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


@pytest.mark.parametrize("text", ["[WIP][Setup](setup.md)", "[WIP][](setup.md)", "![WIP][Setup](<setup.md> 'T')"])
def test_an_inline_link_after_a_bracketed_word(text):
    assert found(text) == [(1, "setup.md", False)]


def test_a_name_with_a_target_wins_over_the_round_brackets():
    assert found("[a][b](text.md)\n\n[b]: b.md") == [(3, "b.md", False)]


@pytest.mark.parametrize("mark", ["- ", "* ", "+ ", "1. ", "2) ", "   -\t", "- - "])
def test_a_target_line_that_starts_a_list_item(mark):
    assert found(f"[see][a]\n\n{mark}[a]: x.md") == [(3, "x.md", False)]


@pytest.mark.parametrize("definition", [
    '[a]: x.md "The\nguide"', "[a]: x.md 'The\nlong\nguide'", "[a]: x.md (The\nguide)",
    '[a]:\nx.md "The\nguide"', '[a]: x.md "\n[no][such]"', '- [a]: x.md "The\n  guide"'])
def test_a_title_that_runs_onto_more_lines(definition):
    assert found(f"[see][a]\n\n{definition}\n") == [(3, "x.md", False)]


@pytest.mark.parametrize("rest", ['\n\nguide"', '\n# guide"', '\n- guide"', '\n```\n```\nguide"', '\nsay "guide"', ""])
def test_a_title_that_does_not_end(rest):
    assert found(f'[see][a]\n[a]: x.md "The{rest}') == [(1, "[a]", True)]


@pytest.mark.parametrize("text, line, name", [
    ("see [the long\nguide][]", 2, "[the long guide]"),
    ("[x][no\npe]", 1, "[no pe]"),
    ("![x][no\n   pe]", 1, "[no pe]"),
    ("> see [the long\n> guide][]", 2, "[the long guide]"),
    ("- see [the long\n  guide][]", 2, "[the long guide]"),
    ("[very\nvery\nlong][]", 3, "[very very long]"),
    ("born in\n1984. [the long\nguide][]", 3, "[the long guide]"),
])
def test_a_use_that_wraps_onto_the_next_line(text, line, name):
    assert found(text) == [(line, name, True)]
    assert found(f"{text}\n\n{name}: x.md") == [(text.count("\n") + 3, "x.md", False)]


def test_a_name_that_wraps_is_reported_on_one_line(tmp_path, capsys):
    (tmp_path / "index.md").write_text("see [the long\nguide][] and [x][no\npe]\n", encoding="utf-8")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out.splitlines() == [
        "index.md:2: [the long guide]: no such reference", "index.md:2: [no pe]: no such reference"]


@pytest.mark.parametrize("between", ["\n\n", "\n- ", "\n# ", "\n> ", "\n---\n", "\n```\n```\n", "\n[a]: #\n"])
def test_a_use_does_not_run_on_into_another_block(between):
    for text in (f"[x][no{between}pe]", f"[the{between}guide][]"):
        assert [f for f in found(text) if f[2]] == []


def test_a_name_that_wraps_where_it_gets_its_target():
    assert found("[x][the guide]\n\n[the\nguide]: x.md") == [(3, "x.md", False)]


def test_code_that_wraps():
    assert found("see `a[0][1]\nb[0][1]\n[c]: c.md\n[d](d.md)` [e](e.md)") == [(4, "e.md", False)]


@pytest.mark.parametrize("text", [
    "a ` here\n\n[b](b.md) `", "- a ` here\n- [b](b.md) `", "1. a `\n2. [b](b.md) `", "# a `\n[b](b.md) `",
    "a | b\n--|--\n` | c\n[b](b.md) | `", "a \\` here\n[b](b.md) `"])
def test_a_lone_backtick_hides_no_link_elsewhere(text):
    assert [link for _, link, _ in found(text)] == ["b.md"]


def test_an_inline_link_that_wraps():
    assert found('[WIP][Setup](setup.md\n"The title") [a\nb](b.md)') == [(1, "setup.md", False), (3, "b.md", False)]


def test_a_target_on_the_next_line_is_no_text():
    assert found('[a]:\nx.md "[b][c]"') == [(1, "x.md", False)]

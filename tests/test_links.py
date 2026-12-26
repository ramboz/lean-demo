import pytest

from mdlinks.cli import main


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


@pytest.mark.parametrize("text", [
    "Run `x =\na[0][1]` now.",
    "Run `x =\n[a](a.md)` now.",
    "> Run `x =\n> a[0][1]` now.",
    "> ```\n> a[0][1]\n> [a](a.md)\n> [g]: g.md\n> ```",
    "> > ~~~\n> > a[0][1]\n> > ~~~",
    "- > ```\n  > a[0][1]\n  > ```",
    "> - ```\n>   a[0][1]\n>   ```",
])
def test_wrapped_and_quoted_code_holds_no_links(links, text):
    assert links(text) == []


@pytest.mark.parametrize("text, line", [
    ("> ```\n> x\n\n[a](a.md)", 4),  # the block ends with the quote
    ("> ```\n> x\n> ```\n> [a](a.md)", 4),
    ("```\n> ```\n```\n[a](a.md)", 4),  # a quoted fence inside code closes nothing
    ("- a ` tick\n- [a](a.md) ` tick", 2),  # code ends with its list item,
    ("a ` tick\n> [a](a.md) ` tick", 2),  # where a quote starts,
    ("> a ` tick\n>\n> [a](a.md) ` tick", 3),  # with a quoted blank line,
    ("| ` |\n| [a](a.md) ` |", 2),  # and with its table row
    ("a \\` tick\n[a](a.md) ` tick", 2),  # a backtick after a backslash opens nothing
])
def test_links_beside_code_are_still_found(links, text, line):
    assert links(text) == [(line, "a.md")]

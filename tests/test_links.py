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


def test_every_kind_of_title(links):
    assert links("[a](a.md 'A title') [b](b.md \"Another\")") == [(1, "a.md"), (1, "b.md")]

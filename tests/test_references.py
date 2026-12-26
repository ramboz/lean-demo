"""Links with the target elsewhere in the file."""
import pytest

from mdlinks.cli import main


@pytest.fixture
def lines(tmp_path, capsys):
    """What the command prints for a file `a.md` with this text. None of the targets is there."""
    def run(text):
        (tmp_path / "a.md").write_text(text, encoding="utf-8")
        main([str(tmp_path)])
        return [x[len("a.md:"):] for x in capsys.readouterr().out.splitlines()]
    return run


def missing(line, name):
    return f"{line}: [{name}]: no such reference"


def gone(line, link="x.md"):
    return f"{line}: {link}: no such file"


def test_a_target_is_checked_once_used_or_not(lines):
    assert lines("[a][g] [b][g]\n\n[g]: x.md\n[u]: y.md\n") == [gone(3), gone(4, "y.md")]


@pytest.mark.parametrize("definition", [
    "   [g]: x.md", "[g]: <x.md>", "[g]: x.md 'T'", "[g]: x.md (T)", '[g]: x.md "[a][b] [c](c.md)"', "- [g]: x.md"])
def test_forms_of_a_target_line(lines, definition):
    assert lines(definition) == [gone(1)]


def test_a_target_on_the_next_line(lines):
    assert lines("[a][g]\n\n[g]:\n  x.md\n") == [gone(4)]


def test_uses_without_a_target(lines):
    assert lines("[a][No]\n![p][no]\n[no][]\n") == [missing(1, "No"), missing(2, "no"), missing(3, "no")]


def test_text_with_brackets_or_over_two_lines(lines):
    assert lines("[![i][one]][two]\n[a [b] c][three]\n[the\nguide][four]\n[x][the\nfive]\n") == [
        missing(1, "one"), missing(1, "two"), missing(2, "three"), missing(4, "four"), missing(5, "the five")]


def test_in_the_order_of_the_line(lines):
    assert lines("[a][no] [b](x.md) [c][nn]") == [missing(1, "no"), gone(1), missing(1, "nn")]


def test_names_are_compared_loosely(lines):
    assert lines("[x][ The \t Guide ]\n[THE GUIDE][]\n\n[the   guide]: x.md\n") == [gone(4)]


def test_code_in_a_name(lines):
    assert lines("[`a`][] [t][`a`] [t][`b`]\n\n[`a`]: x.md\n") == [missing(1, "`b`"), gone(3)]


@pytest.mark.parametrize("text", [
    "[no]", "[no] [nn]", "a[^1] [t][^1] [^1][no]\n\n[^1]: See\n", "`a[0][1]`", "~~~\n[a][b]\n~~~",
    r"\[a][b] and [a]\[b]", "[a]\n\n[b]", "<https://e.com/?a[0][1]>"])
def test_what_is_no_reference(lines, text):
    assert lines(text) == []


def test_brackets_in_the_target_of_a_link(lines):
    assert lines("[t](x[0][1].md)") == [gone(1, "x[0][1].md")]


@pytest.mark.parametrize("definition", ["> [g]: x.md", "    [g]: x.md", '[g]: x.md "say "hi""'])
def test_a_line_that_is_left_out_still_gives_the_name(lines, definition):
    assert lines(f"[a][g]\n\n{definition}\n") == []


@pytest.mark.parametrize("use, line", [("> [x][the\n> guide]", 1), ("> [the\n> guide][]", 2), ("> > [x][the\n> > guide]", 1)])
def test_a_name_wrapped_inside_a_quote(tmp_path, capsys, use, line):
    (tmp_path / "guide.md").write_text("", encoding="utf-8")
    (tmp_path / "index.md").write_text(use + "\n\n[the guide]: guide.md\n", encoding="utf-8")
    assert main([str(tmp_path)]) == 0
    (tmp_path / "index.md").write_text(use + "\n", encoding="utf-8")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr().out == f"index.md:{line}: [the guide]: no such reference\n"

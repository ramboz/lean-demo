"""Links with the target elsewhere in the file."""
import pytest

from mdlinks.cli import main


@pytest.fixture
def run(tmp_path, capsys):
    """The lines for a text in index.md, beside an empty guide.md."""
    def run(text):
        (tmp_path / "guide.md").write_text("# Top\n", encoding="utf-8")
        (tmp_path / "index.md").write_text(text, encoding="utf-8")
        main([str(tmp_path)])
        return capsys.readouterr().out.splitlines()
    return run


def test_targets_are_checked_once_where_they_stand(run):
    text = "[a][g] [a][g]\n[g]: gone.md\n[h]: guide.md#no\n[w]: https://example.com\n"
    assert run(text) == ["index.md:2: gone.md: no such file", "index.md:3: guide.md#no: no such heading"]


@pytest.mark.parametrize("line", [
    "   [g]: <gone.md> 'T'", "[g]: gone.md (T)", '[g]: gone.md "a title\nthat goes on"', "> [g]: gone.md",
    "- [g]: gone.md", '[g]: gone.md "[x](x.md)"',
])
def test_forms_of_a_target(run, line):
    assert run(line + "\n\n[a][g]\n") == ["index.md:1: gone.md: no such file"]


@pytest.mark.parametrize("text", ["[Note]: this is important.", "    [g]: gone.md", "[^1]: Ibid."])
def test_what_is_no_target(run, text):
    assert run(text) == []


@pytest.mark.parametrize("text, names", [
    ("![plan][nope]", ["nope"]),
    ("[a][no] [b][no]", ["no", "no"]),
    ("[a [b] c][no]", ["no"]),
    ("[![i](guide.md)][no]", ["no"]),
    ("[![i][one]][two]", ["one", "two"]),
    ("[a\nlong text][no]", ["no"]),
    ("> [a][two\n> words]", ["two words"]),
    ("[Note]: see [a][no]", ["no"]),
    ("[^1]: [a][no]", ["no"]),
])
def test_names_without_a_target(run, text, names):
    assert [x.split(": ")[1:] for x in run(text)] == [[f"[{n}]", "no such reference"] for n in names]


@pytest.mark.parametrize("text", [
    "[nope] [^1] [text][^1] [^1][nope] [][]",
    "\\[a][b] [a\\][b]",
    "`a[0][1]` and `a\nb[0][1]`\n~~~\n[a][b]\n~~~",
    "[w](https://example.com/?a[0][1]) <https://example.com/a[0][1]>",
    "[a][b](guide.md)",
    "[x][STRASSE] [y][two\nwords]\n\n[straße]: guide.md\n[Two  Words]: guide.md",
    "[a][g]\n\n[g]:\n  guide.md",
    "- item\n\n    [a][g]\n\n    [g]: guide.md",
])
def test_nothing_to_report(run, text):
    assert run(text) == []


def test_in_the_order_of_the_line(run):
    assert run("[a][no] [b](gone.md) [c][nix]") == [
        "index.md:1: [no]: no such reference", "index.md:1: gone.md: no such file", "index.md:1: [nix]: no such reference"]


@pytest.mark.parametrize("text", [
    "> ~~~\n> a[0][1]\n> ~~~",
    "> ```\n> x\n>\n> a[0][1]\n> ```",
    "> > ~~~\n> > a[0][1]\n> > ~~~",
    "- > ~~~\n  > a[0][1]\n  > ~~~",
    "1. item\n\n    ~~~\n    a[0][1]\n    ~~~",
    "Example:\n\n    x = a[0][1]",
    "Example:\n\n\tx = a[0][1]",
    "# Example\n    x = a[0][1]",
    "```\n```\n    x = a[0][1]",
    "    one\n\n    a[0][1]",
    "> Example:\n>\n>     a[0][1]",
    "text\n>     a[0][1]",
    "- item\n\n      a[0][1]",
    "- item\n\nText.\n\n    a[0][1]",
    "- item\n\n> quote\n\n    a[0][1]",
])
def test_code_blocks_hold_no_references(run, text):
    assert run(text) == []


@pytest.mark.parametrize("text, line", [
    ("> ~~~\n> x\n\n[a][no]", 4),
    ("> ~~~\n[a][no]", 2),
    ("Text\n    [a][no]", 2),
    ("> Text\n    [a][no]", 2),
    ("- item\n\n    [a][no]", 3),
    ("- one\n  - two\n\n      [a][no]", 4),
    ("- item\n\n  > quote\n\n    [a][no]", 5),
    ("> - item\n>\n>     [a][no]", 3),
])
def test_indented_text_that_is_no_code(run, text, line):
    assert run(text) == [f"index.md:{line}: [no]: no such reference"]


def test_a_name_in_an_indented_code_block_gives_no_target(run):
    assert run("[a][no]\n\n    [no]: guide.md\n") == ["index.md:1: [no]: no such reference"]


@pytest.mark.parametrize("title", [r'"say \"hi\""', r"'it\'s'", r"(a \) b)", '"goes on \\'])
def test_a_title_with_an_escape(run, title):
    assert run(f"[g]: gone.md {title}\n") == ["index.md:1: gone.md: no such file"]

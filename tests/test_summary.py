import json
import subprocess
import sys

import pytest

from mdlinks.cli import main


@pytest.fixture
def summary(tmp_path, capsys):
    """The exit code, and what stands on stderr with `--summary`, for a folder with these files."""
    def run(**files):
        for name, content in files.items():
            (tmp_path / f"{name}.md").write_bytes(content if isinstance(content, bytes) else content.encode())
        code = main(["--summary", str(tmp_path)])
        return code, capsys.readouterr().err
    return run


def test_the_line_comes_after_the_problems(tmp_path):
    (tmp_path / "a.md").write_text("[b](b.md) [gone](gone.md)\n")
    (tmp_path / "b.md").write_text("[a](a.md)\n![a](a.md)\n")
    done = subprocess.run([sys.executable, "-m", "mdlinks", "--summary", str(tmp_path)],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    assert done.stdout.splitlines() == ["a.md:1: gone.md: no such file", "4 links in 2 files, 1 broken"]
    assert done.returncode == 1


def test_only_problems_on_stdout(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main(["--summary", str(tmp_path)]) == 1
    assert capsys.readouterr() == ("a.md:1: b.md: no such file\n", "1 link in 1 file, 1 broken\n")


def test_one_none_and_more(summary):
    assert summary(a="[a](a.md)") == (0, "1 link in 1 file, 0 broken\n")
    assert summary(a="[a](a.md) [a](a.md)") == (0, "2 links in 1 file, 0 broken\n")
    assert summary(a="", b="") == (0, "0 links in 2 files, 0 broken\n")


def test_links_with_a_scheme_and_in_code_dont_count(summary):
    text = "[w](https://example.com) [m](mailto:me) [s](//example.com) `[c](c.md)` [t](#top)\n\n```\n[c](c.md)\n```\n\n[web]: https://example.com\n"
    assert summary(a=text) == (0, "1 link in 1 file, 0 broken\n")


def test_a_target_on_its_own_line_counts_once(summary):
    assert summary(a="[x][guide] [y][guide] [guide][]\n\n[guide]: a.md\n") == (0, "1 link in 1 file, 0 broken\n")


def test_each_use_of_a_name_without_a_target_counts(summary):
    assert summary(a="[x][no] [y][no]\n") == (1, "2 links in 1 file, 2 broken\n")


def test_unknown_is_named_apart(summary):
    # The file itself and the link to it are unknown. Only what is broken counts as broken.
    assert summary(a="[o](old.md#x) [b](b.md)", old=b"\xe9") == (2, "2 links in 2 files, 1 broken, 2 unknown\n")


def test_no_markdown_files(summary):
    code, err = summary()
    assert code == 2
    assert err.startswith("0 links in 0 files, 0 broken\n") and "no Markdown files" in err


def test_with_json(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main(["--json", str(tmp_path)]) == 1
    plain = capsys.readouterr().out
    assert main(["--json", "--summary", str(tmp_path)]) == 1
    out, err = capsys.readouterr()
    assert out == plain and len(json.loads(out)) == 1
    assert err == "1 link in 1 file, 1 broken\n"

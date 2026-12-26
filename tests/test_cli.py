import io
import json
import subprocess
import sys
from pathlib import Path

import pytest

from mdlinks.cli import main

ROOT = Path(__file__).resolve().parent.parent


def test_fine(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[a](a.md)")
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr() == ("", "")


def test_broken(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main([str(tmp_path)]) == 1
    assert capsys.readouterr() == ("a.md:1: b.md: no such file\n", "")


def test_unknown_wins_over_broken(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    (tmp_path / "old.md").write_bytes(b"\xe9")
    assert main([str(tmp_path)]) == 2
    assert capsys.readouterr().out.splitlines() == ["a.md:1: b.md: no such file", "old.md: unknown: not UTF-8"]


def test_no_folder_and_no_markdown(tmp_path, capsys):
    assert main([str(tmp_path / "no")]) == 2
    assert main([str(tmp_path)]) == 2
    out, err = capsys.readouterr()
    assert out == "" and "is not a folder" in err and "no Markdown files" in err


def test_json_broken(tmp_path, capsys):
    (tmp_path / "guide.md").write_text("# Guide\n\n[s](setup.md)\n")
    assert main(["--json", str(tmp_path)]) == 1
    out, err = capsys.readouterr()
    assert json.loads(out) == [{"path": "guide.md", "line": 3, "link": "setup.md", "problem": "no such file"}]
    assert err == ""


def test_json_in_the_order_of_the_plain_output(tmp_path, capsys):
    (tmp_path / "b.md").write_text("[2](2.md) [1](1.md)\n[0](0.md)\n")
    (tmp_path / "a-b.md").write_text("[x](x.md)\n")
    main(["--json", str(tmp_path)])
    found = json.loads(capsys.readouterr().out)
    assert [(p["path"], p["link"]) for p in found] == [("a-b.md", "x.md"), ("b.md", "2.md"), ("b.md", "1.md"), ("b.md", "0.md")]


def test_json_all_is_well(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[a](a.md)")
    assert main(["--json", str(tmp_path)]) == 0
    assert capsys.readouterr() == ("[]\n", "")


def test_json_shows_what_is_unknown(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[o](old.md#x)")
    (tmp_path / "old.md").write_bytes(b"\xe9")
    assert main(["--json", str(tmp_path)]) == 2
    assert json.loads(capsys.readouterr().out) == [
        {"path": "a.md", "line": 1, "link": "old.md#x", "problem": "unknown: not UTF-8"},
        {"path": "old.md", "line": None, "link": None, "problem": "unknown: not UTF-8"},
    ]


def test_json_other_letters_on_an_ascii_terminal(tmp_path, monkeypatch):
    (tmp_path / "été.md").write_text("[c](café.md)", encoding="utf-8")
    raw = io.BytesIO()
    monkeypatch.setattr(sys, "stdout", io.TextIOWrapper(raw, encoding="ascii"))
    assert main(["--json", str(tmp_path)]) == 1
    sys.stdout.flush()
    found = json.loads(raw.getvalue().decode("utf-8"))
    assert (found[0]["path"], found[0]["link"]) == ("été.md", "café.md")


def test_json_without_markdown_files(tmp_path, capsys):
    assert main(["--json", str(tmp_path)]) == 2
    out, err = capsys.readouterr()
    assert out == "[]\n" and "no Markdown files" in err


def test_summary_after_the_problems(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md) [gone](gone.md)\n")
    (tmp_path / "b.md").write_text("[a](a.md)\n![a](a.md)\n")
    assert main(["--summary", str(tmp_path)]) == 1
    assert capsys.readouterr() == ("a.md:1: gone.md: no such file\n", "4 links in 2 files, 1 broken\n")


def test_summary_comes_last_when_both_streams_are_one(tmp_path):
    (tmp_path / "a.md").write_text("[b](b.md)")
    done = subprocess.run([sys.executable, "-m", "mdlinks", "--summary", str(tmp_path)], cwd=ROOT,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert done.stdout.decode().splitlines() == ["a.md:1: b.md: no such file", "1 link in 1 file, 1 broken"]


def test_summary_of_one_and_of_none(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[a](a.md)")
    assert main(["--summary", str(tmp_path)]) == 0
    assert capsys.readouterr() == ("", "1 link in 1 file, 0 broken\n")
    (tmp_path / "a.md").write_text("no links")
    main(["--summary", str(tmp_path)])
    assert capsys.readouterr().err == "0 links in 1 file, 0 broken\n"


def test_summary_counts_the_links_that_are_checked(tmp_path, capsys):
    (tmp_path / "a.md").write_text(
        "[w](https://example.com/) [m](mailto:a) [n](//host/x) `[c](c.md)`\n"
        "```\n[c](c.md)\n```\n"
        "[a](a.md) [a](a.md) ![i](a.md) [top](#)\n"
        "[g][guide] [guide][] [x][nope] [nope][]\n\n"
        "[guide]: a.md\n[web]: https://example.com/\n")
    main(["--summary", str(tmp_path)])
    assert capsys.readouterr().err == "7 links in 1 file, 2 broken\n"


def test_summary_names_what_is_unknown_apart(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[o](old.md#x) [b](b.md)")
    (tmp_path / "old.md").write_bytes(b"\xe9")
    assert main(["--summary", str(tmp_path)]) == 2
    assert capsys.readouterr().err == "2 links in 2 files, 1 broken, 1 link unknown, 1 file or folder unknown\n"
    (tmp_path / "a.md").write_text("[o](old.md#x) [p](old.md#y)")
    (tmp_path / "older.md").write_bytes(b"\xe9")
    main(["--summary", str(tmp_path)])
    assert capsys.readouterr().err == "2 links in 3 files, 0 broken, 2 links unknown, 2 files or folders unknown\n"


def test_summary_with_json(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[a](a.md)")
    assert main(["--json", "--summary", str(tmp_path)]) == 0
    assert capsys.readouterr() == ("[]\n", "1 link in 1 file, 0 broken\n")


def test_summary_without_markdown_files_or_folder(tmp_path, capsys):
    assert main(["--summary", str(tmp_path)]) == 2
    assert capsys.readouterr().err.startswith("0 links in 0 files, 0 broken\n")
    assert main(["--summary", str(tmp_path / "no")]) == 2
    assert capsys.readouterr().err == f"mdlinks: {tmp_path / 'no'} is not a folder\n"


@pytest.mark.parametrize("options", [["--quiet"], ["--quiet", "--json"]])
def test_quiet_prints_nothing_on_stdout(tmp_path, capsys, options):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main([*options, str(tmp_path)]) == 1
    assert capsys.readouterr() == ("", "")


def test_quiet_keeps_the_exit_code(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[a](a.md)")
    assert main(["--quiet", str(tmp_path)]) == 0
    (tmp_path / "old.md").write_bytes(b"\xe9")
    assert main(["--quiet", str(tmp_path)]) == 2
    assert capsys.readouterr() == ("", "")


def test_quiet_keeps_stderr(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main(["--quiet", "--summary", str(tmp_path)]) == 1
    assert capsys.readouterr() == ("", "1 link in 1 file, 1 broken\n")
    assert main(["--quiet", str(tmp_path / "no")]) == 2
    assert capsys.readouterr() == ("", f"mdlinks: {tmp_path / 'no'} is not a folder\n")
    (tmp_path / "a.md").unlink()
    assert main(["--quiet", "--json", str(tmp_path)]) == 2
    assert capsys.readouterr() == ("", f"mdlinks: no Markdown files in {tmp_path}\n")

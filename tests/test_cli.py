import io
import json
import sys

from mdlinks.cli import main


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

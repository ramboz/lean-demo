import json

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


def test_json_a_broken_link(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main(["--json", str(tmp_path)]) == 1
    out, err = capsys.readouterr()
    assert json.loads(out) == [{"path": "a.md", "line": 1, "link": "b.md", "problem": "no such file"}]
    assert err == ""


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


def test_json_is_plain_ascii(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[c](café.md)", encoding="utf-8")
    assert main(["--json", str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert out.isascii() and json.loads(out)[0]["link"] == "café.md"


def test_quiet(tmp_path, capsys):
    (tmp_path / "a.md").write_text("[b](b.md)")
    assert main(["--quiet", str(tmp_path)]) == 1
    assert capsys.readouterr() == ("", "")

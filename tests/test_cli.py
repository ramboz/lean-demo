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

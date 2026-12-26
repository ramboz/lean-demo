from mdlinks.cli import main


def test_a_name_is_taken_as_it_is_written(tmp_path):
    (tmp_path / "a%20b.md").write_text("# A\n")
    (tmp_path / "index.md").write_text("[a](a%20b.md)")
    assert main([str(tmp_path)]) == 0

import os

import pytest

from mdlinks.cli import main


@pytest.fixture
def lines(capsys):
    """What the command prints for a folder."""
    def run(folder):
        main([str(folder)])
        return capsys.readouterr().out.splitlines()
    return run


def write(folder, **files):
    for name, text in files.items():
        (folder / f"{name}.md").write_text(text, encoding="utf-8")


def test_a_link_is_followed_from_its_own_file(tmp_path, lines):
    (tmp_path / "guide").mkdir()
    (tmp_path / "guide/a.md").write_text("[b](b.md)\n[up](../index.md)\n[c](c.md)\n[top](/guide/b.md)\n[x](x.md#x)\n")
    write(tmp_path / "guide", b="")
    write(tmp_path, index="[g](guide) [no](b.md)")
    assert lines(tmp_path) == ["guide/a.md:3: c.md: no such file", "guide/a.md:5: x.md#x: no such file", "index.md:1: b.md: no such file"]


def test_web_links_and_the_top_are_left_alone(tmp_path, lines):
    write(tmp_path, a="[w](https://example.com/x.md) [m](mailto:me) [s](//example.com) [h](#top)")
    assert lines(tmp_path) == []


def test_files_are_sorted_as_text(tmp_path, lines):
    (tmp_path / "a").mkdir()
    write(tmp_path / "a", z="[x](x.md)")
    write(tmp_path, b="[x](x.md)")
    (tmp_path / "a-b.md").write_text("[x](x.md)")
    assert [x.split(":")[0] for x in lines(tmp_path)] == ["a-b.md", "a/z.md", "b.md"]


def test_dot_folders_and_node_modules_are_left_out(tmp_path, lines):
    write(tmp_path, a="[y](y.md)")
    for name in (".git", "node_modules"):
        (tmp_path / name).mkdir()
        write(tmp_path / name, a="[x](x.md)")
    assert lines(tmp_path) == ["a.md:1: y.md: no such file"]


def test_what_cannot_be_read_is_unknown(tmp_path, lines):
    (tmp_path / "old.md").write_bytes(b"caf\xe9 [x](x.md)")
    assert lines(tmp_path) == ["old.md: unknown: not UTF-8"]


@pytest.mark.skipif(not hasattr(os, "getuid") or os.getuid() == 0, reason="root can read everything")
def test_a_closed_folder_is_unknown(tmp_path, lines):
    (tmp_path / "closed").mkdir()
    write(tmp_path, a="[x](closed/x.md)")
    (tmp_path / "closed").chmod(0)
    try:
        assert lines(tmp_path) == ["a.md:1: closed/x.md: unknown: Permission denied", "closed: unknown: Permission denied"]
    finally:
        (tmp_path / "closed").chmod(0o700)

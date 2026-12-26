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


def test_percent_stands_for_a_character_in_names_folders_and_images(tmp_path, lines):
    (tmp_path / "old files").mkdir()
    write(tmp_path / "old files", a="")
    write(tmp_path, **{"my notes": "", "café": ""})
    (tmp_path / "my picture.png").write_bytes(b"")
    write(tmp_path, index="[n](my%20notes.md) [s](<my notes.md>) [c](caf%C3%A9.md) [a](old%20files/a.md) ![p](my%20picture.png)")
    assert lines(tmp_path) == []


def test_a_name_is_decoded_once(tmp_path, lines):
    write(tmp_path, **{"100%25": "", "index": "[p](100%2525.md)"})
    assert lines(tmp_path) == []
    (tmp_path / "100%25.md").rename(tmp_path / "100%.md")
    assert lines(tmp_path) == ["index.md:1: 100%2525.md: no such file"]


def test_an_encoded_hash_is_part_of_the_name(tmp_path, lines):
    (tmp_path / "c").write_text("")
    write(tmp_path, index="[c](c%23.md)")
    assert lines(tmp_path) == ["index.md:1: c%23.md: no such file"]
    write(tmp_path, **{"c#": ""})
    assert lines(tmp_path) == []


def test_a_missing_encoded_name_is_shown_as_written(tmp_path, lines):
    write(tmp_path, index="[n](no%20notes.md)")
    assert lines(tmp_path) == ["index.md:1: no%20notes.md: no such file"]


def test_no_file_has_a_zero_byte_in_its_name(tmp_path, lines):
    write(tmp_path, index="[n](a%00.md)")
    assert lines(tmp_path) == ["index.md:1: a%00.md: no such file"]

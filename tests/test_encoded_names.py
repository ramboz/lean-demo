"""Names written with `%` and two hex digits."""
import pytest

from mdlinks.cli import main


@pytest.fixture
def run(tmp_path, capsys):
    """The exit code and the lines for a text, with the given files beside it."""
    def run(text, *files):
        for name in files:
            (tmp_path / name).parent.mkdir(exist_ok=True)
            (tmp_path / name).write_bytes(b"")
        (tmp_path / "index.md").write_text(text, encoding="utf-8")
        code = main([str(tmp_path)])
        return code, capsys.readouterr().out.splitlines()
    return run


def test_a_space(run):
    assert run("[n](my%20notes.md) [n](<my notes.md>)", "my notes.md") == (0, [])


def test_other_characters_folders_and_images(run):
    text = "[c](caf%C3%A9.md) [a](old%20files/a.md) ![p](my%20picture.png) [l](caf%c3%a9.md#top)"
    assert run(text, "café.md", "old files/a.md", "my picture.png") == (0, [])


def test_decoded_once(run):
    assert run("[p](100%2525.md)", "100%25.md") == (0, [])


def test_not_decoded_twice(run):
    assert run("[p](100%2525.md)", "100%.md") == (1, ["index.md:1: 100%2525.md: no such file"])


def test_an_encoded_hash_is_part_of_the_name(run):
    assert run("[c](c%23.md)", "c#.md") == (0, [])


def test_an_encoded_hash_does_not_start_a_heading(run):
    assert run("[c](c%23.md)", "c") == (1, ["index.md:1: c%23.md: no such file"])


@pytest.mark.parametrize("link", ["no%20notes.md", "a%00.md", "caf%E9.md"])
def test_a_missing_file_is_reported_as_written(run, link):
    assert run(f"[n]({link})") == (1, [f"index.md:1: {link}: no such file"])

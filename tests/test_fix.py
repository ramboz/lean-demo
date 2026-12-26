"""Correcting links to files that have moved."""
import json

import pytest

from mdlinks.cli import main


@pytest.fixture
def run(tmp_path, capsys):
    """The exit code, the lines, and what `index.md` holds afterwards."""
    def run(text, *files, options=("--fix",)):
        for name in files:
            (tmp_path / name).parent.mkdir(exist_ok=True)
            (tmp_path / name).write_bytes(b"")
        (tmp_path / "index.md").write_bytes(text.encode("utf-8"))
        code = main([*options, str(tmp_path)])
        return code, capsys.readouterr().out.splitlines(), (tmp_path / "index.md").read_bytes().decode("utf-8")
    return run


def test_a_file_that_moved(run):
    assert run("[s](setup.md)", "guide/setup.md") == (0, ["index.md:1: setup.md: now guide/setup.md"], "[s](guide/setup.md)")


@pytest.mark.parametrize("files", [(), ("a/setup.md", "b/setup.md")])
def test_none_or_two_of_that_name(run, files):
    assert run("[s](setup.md)", *files) == (1, ["index.md:1: setup.md: no such file"], "[s](setup.md)")


def test_all_else_stays(run):
    text = '# A\r\n[s]({0}setup.md#top "Set up") `[s](setup.md)` ![s](<{0}setup.md>)\r\n```\r\n[s](setup.md)\r\n```\r\n'
    assert run(text.format(""), "guide/setup.md")[2] == text.format("guide/")


def test_a_name_with_a_space(run):
    assert run("[n](my%20notes.md)", "old files/my notes.md")[2] == "[n](old%20files/my%20notes.md)"


def test_nothing_changes_without_the_option(run):
    assert run("[s](setup.md)", "guide/setup.md", options=())[2] == "[s](setup.md)"


def test_json_can_still_be_read(run):
    code, lines, _ = run("[s](setup.md)", "guide/setup.md", options=("--fix", "--json"))
    assert (code, json.loads("\n".join(lines))) == (0, [])

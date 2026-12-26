"""002-01: Links to headings are checked."""
import pytest


def test_1_in_the_same_file_and_in_another(docs):
    docs.write("guide.md", "# Guide\n\n## Install\n")
    docs.write("index.md", "# Index\n[i](guide.md#install) [x](#index)\n[u](guide.md#usage)\n[n](#nope)\n[g](gone.md#install)\n")
    done = docs.run()
    assert done.lines == ["index.md:3: guide.md#usage: no such heading", "index.md:4: #nope: no such heading",
                          "index.md:5: gone.md#install: no such file"]
    assert done.code == 1


def test_2_what_is_a_heading(docs):
    docs.write("a.md", "#one\n####### Two\n```sh\n# Three\n```\n   ###### Four\n\n[1](#one) [2](#two) [3](#three) [4](#four)\n")
    assert docs.run().lines == [f"a.md:8: #{x}: no such heading" for x in ("one", "two", "three")]


@pytest.mark.parametrize("heading, anchor", [
    ("## Getting started", "getting-started"),
    ("# What's new?", "whats-new"),
    ("### Set-up & tools", "set-up--tools"),
    ("## Über uns", "über-uns"),
])
def test_3_anchors(docs, heading, anchor):
    docs.write("a.md", f"{heading}\n\n[x](#{anchor}) [y](#{anchor}-x)\n")
    assert docs.run().lines == [f"a.md:3: #{anchor}-x: no such heading"]


def test_4_encoded_or_exact(docs):
    docs.write("a.md", "# Über uns\n# Install\n[u](#%C3%BCber-uns)\n[i](#Install)\n")
    assert docs.run().lines == ["a.md:4: #Install: no such heading"]


def test_5_always_fine(docs):
    docs.write("tool.py", "x = 1\n")
    docs.write("a.md", "[a](#) [b](#top) [c](tool.py#L10)\n")
    done = docs.run()
    assert (done.lines, done.code) == ([], 0)

"""002-02: Repeated headings, underlined headings and anchors by hand."""


def broken(docs, text, *anchors):
    """The anchors that are broken in a file with this text."""
    docs.write("a.md", text)
    docs.write("b.md", "\n".join(f"[x](a.md#{a})" for a in anchors))
    lines = docs.run().lines
    assert all(x.endswith(": no such heading") for x in lines)
    return [x.split("#")[1].split(":")[0] for x in lines]


def test_1_a_repeated_heading_has_a_number(docs):
    assert broken(docs, "## Usage\n\n## Usage\n\n## Usage\n", "usage", "usage-1", "usage-2", "usage-3") == ["usage-3"]


def test_2_the_number_goes_up_until_it_is_free(docs):
    assert broken(docs, "## Usage\n\n## Usage 1\n\n## Usage\n", "usage", "usage-1", "usage-2", "usage-3") == ["usage-2", "usage-3"]


def test_3_underlined_headings(docs):
    text = "The guide\n=========\n\nInstall it\n---\n\nSome text.\n\n---\n"
    assert broken(docs, text, "the-guide", "install-it", "some-text") == ["some-text"]


def test_5_anchors_by_hand(docs):
    text = '<a id="old-name"></a>\n\nText <a name="Other">here</a>\n\n`<a id="code">`\n'
    assert broken(docs, text, "old-name", "Other", "other", "code") == ["other", "code"]

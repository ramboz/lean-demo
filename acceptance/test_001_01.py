"""001-01: Fix links to files with a space in their name."""


def fine(docs):
    done = docs.run()
    assert (done.lines, done.code) == ([], 0)


def test_1_a_space(docs):
    docs.write("my notes.md")
    docs.write("index.md", "[n](my%20notes.md) and [n](<my notes.md>)")
    fine(docs)


def test_2_other_characters_folders_and_images(docs):
    docs.write("café.md")
    docs.write("old files/a.md")
    docs.write("my picture.png")
    docs.write("index.md", "[c](caf%C3%A9.md) [a](old%20files/a.md) ![p](my%20picture.png)")
    fine(docs)


def test_3_decoded_once(docs):
    docs.write("100%25.md")
    docs.write("index.md", "[p](100%2525.md)")
    fine(docs)


def test_5_a_missing_file_is_still_reported(docs):
    docs.write("index.md", "[n](no%20notes.md)")
    done = docs.run()
    assert done.code == 1
    assert len(done.lines) == 1 and done.lines[0].endswith(": no such file")

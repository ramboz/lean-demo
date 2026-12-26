"""003-01: Links with the target elsewhere in the file."""


def test_1_the_target_is_checked_where_it_stands(docs):
    docs.write("guide.md")
    docs.write("index.md", "[a][guide], [b][gone] and [c][gone]\n\n[guide]: guide.md\n[gone]: gone.md\n[unused]: unused.md\n")
    done = docs.run()
    assert done.lines == ["index.md:4: gone.md: no such file", "index.md:5: unused.md: no such file"]
    assert done.code == 1


def test_2_spaces_angle_brackets_and_a_title(docs):
    docs.write("my guide.md")
    docs.write("index.md", '   [guide]: <my guide.md> "The guide"\n   [gone]: <my gone.md> "Gone"\n')
    assert docs.run().lines == ["index.md:2: my gone.md: no such file"]


def test_3_a_name_without_a_target(docs):
    docs.write("index.md", "# Index\n\n[the guide][nope]\n\n[nope][]\n")
    done = docs.run()
    assert done.lines == ["index.md:3: [nope]: no such reference", "index.md:5: [nope]: no such reference"]
    assert done.code == 1


def test_4_names_are_compared_loosely(docs):
    docs.write("guide.md")
    docs.write("index.md", "[x][The  Guide]\n\n[the guide]: guide.md\n")
    assert docs.run().lines == []


def test_5_ordinary_text_and_footnotes(docs):
    docs.write("index.md", "[nope] and a note[^1]\n\n[^1]: See there\n")
    done = docs.run()
    assert (done.lines, done.code) == ([], 0)


def test_6_code(docs):
    docs.write("index.md", "`a[0][1]`\n\n```\n[a][b]\n[c]: gone.md\n```\n")
    assert docs.run().lines == []

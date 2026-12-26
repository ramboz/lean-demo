"""003-02: Links to a file that has moved are corrected."""


def test_1_and_2_a_link_to_a_file_that_moved(docs):
    docs.write("guide/setup.md")
    docs.write("index.md", "# Index\n\n[s](setup.md)\n")
    docs.write("notes/a.md", "[s](setup.md)\n")
    done = docs.run("--fix")
    assert docs.read("index.md") == "# Index\n\n[s](guide/setup.md)\n"
    assert docs.read("notes/a.md") == "[s](../guide/setup.md)\n"
    assert done.lines == ["index.md:3: setup.md: now guide/setup.md", "notes/a.md:1: setup.md: now ../guide/setup.md"]
    assert done.code == 0


def test_3_none_or_two_of_that_name(docs):
    docs.write("a/two.md")
    docs.write("b/two.md")
    docs.write("index.md", "[t](two.md)\n[n](none.md)\n")
    done = docs.run("--fix")
    assert docs.read("index.md") == "[t](two.md)\n[n](none.md)\n"
    assert done.lines == ["index.md:1: two.md: no such file", "index.md:2: none.md: no such file"]
    assert done.code == 1


def test_4_all_else_stays(docs):
    docs.write("guide/setup.md", "# Setup\n")
    docs.write("index.md", '# Index\r\n\r\n[s](setup.md#setup "Set up") `[s](setup.md)`\r\n')
    docs.run("--fix")
    assert docs.read("index.md") == '# Index\r\n\r\n[s](guide/setup.md#setup "Set up") `[s](setup.md)`\r\n'


def test_5_not_without_the_option(docs):
    docs.write("guide/setup.md")
    docs.write("index.md", "[s](setup.md)\n")
    done = docs.run()
    assert docs.read("index.md") == "[s](setup.md)\n"
    assert (done.lines, done.code) == (["index.md:1: setup.md: no such file"], 1)

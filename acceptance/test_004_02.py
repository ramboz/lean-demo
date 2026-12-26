"""004-02: A line that sums up."""


def printed(done):
    return done.lines + done.err.splitlines()


def test_1_after_the_problems(docs):
    docs.write("a.md", "[b](b.md) [gone](gone.md)\n")
    docs.write("b.md", "[a](a.md)\n![a](a.md)\n")
    done = docs.run("--summary")
    assert printed(done) == ["a.md:1: gone.md: no such file", "4 links in 2 files, 1 broken"]
    assert done.code == 1


def test_2_one_and_none_broken(docs):
    docs.write("a.md", "[a](a.md)\n")
    done = docs.run("--summary")
    assert (printed(done), done.code) == (["1 link in 1 file, 0 broken"], 0)
    docs.write("a.md", "[a](a.md) [a](a.md)\n")
    assert printed(docs.run("--summary")) == ["2 links in 1 file, 0 broken"]


def test_3_what_counts(docs):
    docs.write("a.md", "[w](https://example.com/) `[c](c.md)` [a](a.md)\n[g][guide]\n\n[guide]: a.md\n")
    assert printed(docs.run("--summary"))[-1] == "2 links in 1 file, 0 broken"


def test_4_with_json(docs):
    docs.write("a.md", "[b](b.md)\n")
    done = docs.run("--json", "--summary")
    assert done.json == [{"path": "a.md", "line": 1, "link": "b.md", "problem": "no such file"}]
    assert "1 link in 1 file, 1 broken" in done.err


def test_6_only_when_asked(docs):
    docs.write("a.md", "[a](a.md)\n")
    assert printed(docs.run()) == []

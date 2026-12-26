"""006-01: Problems are not printed."""


def test_1_and_2_nothing_on_stdout_and_the_same_exit_code(docs):
    docs.write("a.md", "[gone](gone.md)\n")
    done = docs.run("--quiet")
    assert (done.lines, done.code) == ([], 1)
    docs.write("a.md", "[a](a.md)\n")
    assert docs.run("--quiet").code == 0


def test_1_with_json(docs):
    docs.write("a.md", "[gone](gone.md)\n")
    done = docs.run("--quiet", "--json")
    assert (done.lines, done.code) == ([], 1)


def test_3_stderr_stays(docs):
    docs.write("a.md", "[gone](gone.md)\n")
    assert "1 link in 1 file, 1 broken" in docs.run("--quiet", "--summary").err


def test_4_only_when_asked(docs):
    docs.write("a.md", "[gone](gone.md)\n")
    assert docs.run().lines == ["a.md:1: gone.md: no such file"]

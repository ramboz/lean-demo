"""004-01: The results as JSON."""


def test_1_and_4_a_broken_link(docs):
    docs.write("guide.md", "# Guide\n\n[s](setup.md)\n")
    done = docs.run("--json")
    assert done.json == [{"path": "guide.md", "line": 3, "link": "setup.md", "problem": "no such file"}]
    assert done.code == 1


def test_2_the_order_of_the_plain_output(docs):
    docs.write("b.md", "[2](2.md) [1](1.md)\n[0](0.md)\n")
    docs.write("a/z.md", "[x](x.md)\n")
    docs.write("a-b.md", "[x](x.md)\n")
    data = [f"{x['path']}:{x['line']}: {x['link']}: {x['problem']}" for x in docs.run("--json").json]
    assert len(data) == 5 and data == docs.run().lines


def test_3_and_4_all_is_well(docs):
    docs.write("a.md", "[a](a.md)")
    done = docs.run("--json")
    assert (done.json, done.code) == ([], 0)


def test_5_other_letters(docs):
    docs.write("a.md", "[c](café.md)")
    assert docs.run("--json", PYTHONIOENCODING="ascii").json[0]["link"] == "café.md"


def test_6_the_plain_output_stays(docs):
    docs.write("a.md", "[b](b.md)")
    done = docs.run()
    assert (done.lines, done.code) == (["a.md:1: b.md: no such file"], 1)

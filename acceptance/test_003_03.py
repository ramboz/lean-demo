"""003-03: See what would be corrected."""


def test_1_and_2_it_only_says_what_it_would_do(docs):
    docs.write("guide/setup.md")
    docs.write("index.md", "# Index\n\n[s](setup.md)\n")
    done = docs.run("--fix", "--dry-run")
    assert done.lines == ["index.md:3: setup.md: would be guide/setup.md"]
    assert done.code == 1
    assert docs.read("index.md") == "# Index\n\n[s](setup.md)\n"


def test_3_only_with_fix(docs):
    docs.write("index.md")
    assert docs.run("--fix", "--dry-run").code == 0
    done = docs.run("--dry-run")
    assert done.code == 2 and "--fix" in done.err

"""Runs the real command on a folder made for the test."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


class Result:
    def __init__(self, done):
        self.code, self.out, self.err = done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8", "replace")
        self.lines = self.out.splitlines()

    @property
    def json(self):
        return json.loads(self.out)


class Docs:
    """The folder `docs` that mdlinks is run on."""

    def __init__(self, top):
        self.top, self.folder = top, top / "docs"
        self.folder.mkdir()

    def write(self, name, content=""):
        path = self.folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))

    def read(self, name):
        return (self.folder / name).read_bytes().decode("utf-8")

    def run(self, *options, **env):
        env = {**os.environ, "PYTHONPATH": str(ROOT), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", **env}
        return Result(subprocess.run([sys.executable, "-m", "mdlinks", *options, "docs"], cwd=self.top, env=env,
                                     capture_output=True, timeout=30))


@pytest.fixture
def docs(tmp_path):
    return Docs(tmp_path)

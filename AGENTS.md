# mdlinks: agent guide

mdlinks checks the local links in a folder of Markdown files. Python 3.9+, standard library only. [README.md](README.md) says what it does.

| Where | What |
|---|---|
| `mdlinks/` | the code: `links.py` finds links in a text, `check.py` follows them, `cli.py` is the command |
| `tests/` | the project's own tests |
| `acceptance/` | the owner's tests, one file per slice. Never change them |
| `docs/specs/` | the plans, as slices |
| `docs/decisions/` | decisions that hold for all work |

- Run the tests with `.venv/bin/pytest`, and `.venv/bin/ruff check .`. If there is no `.venv`, make it with the `setup` command of `servo.json`.
- `servo.json` has the checks that every pull request has to pass, and the owner's files in `owner_files`.
- New behaviour comes with tests in `tests/`. An option that a user can see is described in `README.md`.

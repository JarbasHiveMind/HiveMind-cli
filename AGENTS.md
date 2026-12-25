# AGENTS.md: HiveMind-cli

## Purpose

A terminal client for hivemind-core: typed commands go out, `speak` answers show as text.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_cli_terminal/__init__.py` | `Client`, `JarbasCliTerminal` (plain), `JarbasCursesTerminal`, the fault lines |
| `hivemind_cli_terminal/__main__.py` | The `hivemind-cli` command, the network scan and the exit codes |
| `tests/e2e/` | Tests against a real `hivemind-core` through `hivescope` |
| `tests/test_identity_app_name.py` | The identity name of the client |
| `docs/` | User and contributor pages, start at `docs/index.md` |
| `docs/check_examples.py` | Compares the tables of the pages with the source |

## Set up and test

```bash
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[e2e]'
.venv/bin/python -m pytest tests/        # .github/workflows/build_tests.yml
uvx ruff check .                         # .github/workflows/lint.yml
python3 docs/check_examples.py           # after a change to the code or the docs
```

## Rules

Tests enforce these rules:

- The identity name is `hivemind-cli` (`test_identity_app_name.py`).
- Each fault prints one line and no traceback (`test_faults.py`).
- A server that refuses the client ends the CLI. Do not add a retry loop around a refusal (`test_faults.py`).
- A scan connects with the password, and closes a client that fails to connect (`test_scan.py`).

Keep these rules in a change:

- Check a change to input or output in the plain interface and in the full screen interface.
- Keep the fallback to plain mode when `curses` is not available.
- Do not store a real credential in source, tests or docs.
- A change of an option, a default or a printed line changes `README.md` and `docs/` in the same PR.
- Floor pins only, all metadata in `pyproject.toml`, no lockfile, no install from git.
- Do not edit `version.py` or `CHANGELOG.md`.
- Branch from `dev` and open a draft PR into `dev`.

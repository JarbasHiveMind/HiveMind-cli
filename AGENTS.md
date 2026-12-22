# AGENTS.md: HiveMind-cli

## Purpose

A terminal client for hivemind-core: typed commands go out, `speak` answers show as text.

## Map

| Path | Content |
| :--- | :--- |
| `hivemind_cli_terminal/__init__.py` | `JarbasCliTerminal` (plain) and `JarbasCursesTerminal` |
| `hivemind_cli_terminal/__main__.py` | The `hivemind-cli` command and the network scan |
| `tests/e2e/` | Tests against a real `hivemind-core` through `hivescope` |
| `docs/` | User and contributor pages, start at `docs/index.md` |

## Set up and test

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

## Rules

- The identity name is `hivemind-cli`.
- A rejected access key or password ends the process with an error. Do not add a retry loop around it.
- Do not store a credential in source, tests or docs.
- Curses mode and plain mode send and show the same messages. Check a change in both.
- Keep the fallback to plain mode when `curses` is not available.
- A change of an option or default changes `README.md` and `docs/` in the same PR.
- Floor pins only, all metadata in `pyproject.toml`, no lockfile, no install from git.
- Do not edit `version.py` or `CHANGELOG.md`.
- Branch from `dev` and open a draft PR into `dev`.

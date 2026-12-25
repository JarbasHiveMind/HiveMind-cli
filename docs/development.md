# Run the tests

<!-- agent-hint
covers: how to run the tests, what they replace and what CI runs
source: tests/, pyproject.toml, .github/workflows/
generated: no
verify: python3 docs/check_examples.py
see: index.md
-->

This page is for contributors.

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-cli
cd HiveMind-cli
uv venv
uv pip install --python .venv/bin/python --prerelease=allow -e '.[e2e]'
.venv/bin/python -m pytest tests/
uvx ruff check .
```

The `test` extra is the same as `e2e`. The `license` extra holds `pytest` and `lichecker`.

## Test files

Most tests start a real `hivemind-core` on a local WebSocket with [hivescope](https://github.com/JarbasHiveMind/hivescope),
and connect the real CLI code to it.

| File | What it examines | What it replaces |
| :--- | :--- | :--- |
| `tests/e2e/test_cli_client.py` | Commands and answers | Keyboard input and the printed answers |
| `tests/e2e/test_faults.py` | The line for each fault, the retries and the exit codes | The keyboard. One test runs the full screen in a pseudo-terminal. |
| `tests/e2e/test_scan.py` | The connection to a server that a scan finds | The scan and the keyboard |
| `tests/e2e/test_acl.py` | Message types that a client may send | The CLI itself: test satellites connect to the server |
| `tests/e2e/test_bridge1_conformance.py` | Session and source fields of messages between a client and the agent bus | The CLI itself: test satellites connect to the server |
| `tests/test_identity_app_name.py` | The identity of the CLI | The client and the identity |

## CI

| Workflow file | What it does |
| :--- | :--- |
| `build_tests.yml` | Builds the package, installs it with the `e2e` extra and runs `tests/` |
| `coverage.yml` | Reports the test coverage of `hivemind_cli_terminal` |
| `lint.yml` | Runs `ruff check` |
| `license_tests.yml` | Examines the licenses of the dependencies, as a warning only |
| `pip_audit.yml` | Examines the dependencies for known vulnerabilities |
| `repo_health.yml` | Examines the repository files |
| `release_preview.yml` | Shows the next version of a pull request |
| `release_workflow.yml` | Publishes a prerelease after a merge into `dev` |
| `publish_stable.yml` | Publishes a stable release from `master` |
| `conventional-label.yaml` | Labels a pull request from its title |

---
[← Troubleshooting](troubleshooting.md) · [Home](index.md)

# Run the tests

<!-- agent-hint
covers: how to run the tests, what they replace and what CI runs
source: tests/e2e/, pyproject.toml, .github/workflows/
generated: no
verify: test -f tests/e2e/test_cli_client.py && grep -q "install_extras: 'e2e'" .github/workflows/build_tests.yml
see: index.md
-->

This page is for contributors.

```bash
git clone https://github.com/JarbasHiveMind/HiveMind-cli
cd HiveMind-cli
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow -e '.[e2e]'
pytest tests/
```

All tests are in `tests/e2e/`. [hivescope](https://github.com/JarbasHiveMind/hivescope) starts a real `hivemind-core`
on a local WebSocket, and the real terminal class connects to it. The tests call `say()` in place of keyboard input and
replace `speak()` to collect the answers. They do not test the curses screen.

| File | What it examines |
| :--- | :--- |
| `test_cli_client.py` | Commands and answers |
| `test_acl.py` | Message types that the client may send |
| `test_bridge1_conformance.py` | Session and source fields of bridged messages |

CI runs `tests/` on Python 3.11 to 3.13, plus coverage, lint, license and dependency audit workflows.

---
[← Troubleshooting](troubleshooting.md) · [Home](index.md)

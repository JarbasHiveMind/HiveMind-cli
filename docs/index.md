# HiveMind CLI documentation

<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: python3 docs/check_examples.py
see: ../README.md
-->

A keyboard client for hivemind-core: type a command and read the answer.

## Quickstart

```bash
uv pip install --prerelease=allow HiveMind-cli
hivemind-client --app hivemind-cli set-identity --key <access_key> --password <password> --host <server_address>
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

The prerelease is necessary because the stable release has no `hivemind-cli` command. The server part comes first.
Read [Getting started](getting-started.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Getting started](getting-started.md) | A local server, a client entry, the identity and the first answer |
| [Configuration](configuration.md) | Command options, TLS and the identity file |
| [Usage](usage.md) | Plain mode, pipes, SSH sessions, the network scan and exit codes |
| [Architecture](architecture.md) | The messages, the connection and the Python classes |
| [Troubleshooting](troubleshooting.md) | What each line of the CLI means and how to repair the fault |
| [Development](development.md) | How to run the tests, and what CI runs |

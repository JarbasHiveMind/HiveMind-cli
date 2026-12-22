# HiveMind CLI documentation

<!-- agent-hint
covers: the reading order of the docs and one line for each page
source: docs/
generated: no
verify: diff <(ls docs/*.md | grep -v index.md | xargs -n1 basename | sort) <(grep -o '([a-z0-9-]*\.md)' docs/index.md | tr -d '()' | sort -u)
see: ../README.md
-->

A keyboard client for hivemind-core: type a command and read the answer.

## Quickstart

```bash
uv pip install --prerelease=allow HiveMind-cli
hivemind-client --app hivemind-cli set-identity --key <access_key> --password <password> --host <server_address>
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

The server part comes first. Read [Getting started](getting-started.md).

## Pages

| Page | What you get there |
| :--- | :--- |
| [Getting started](getting-started.md) | A local server, a client entry, the identity and the first answer |
| [Configuration](configuration.md) | Command options, TLS and the identity file |
| [Usage](usage.md) | Plain mode in scripts, SSH sessions and the local network scan |
| [Architecture](architecture.md) | The messages that go over the connection |
| [Troubleshooting](troubleshooting.md) | What each error message means and how to repair it |
| [Development](development.md) | Run the tests, and what CI runs |

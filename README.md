# HiveMind CLI

<!-- agent-hint
covers: what HiveMind-cli is, how to install it and connect it to hivemind-core
source: hivemind_cli_terminal/__main__.py, pyproject.toml
generated: no
verify: grep -q 'app_name="hivemind-cli"' hivemind_cli_terminal/__init__.py && grep -q 'hivemind-client --app hivemind-cli set-identity' README.md
see: docs/index.md
-->

`hivemind-cli` is a terminal client for [HiveMind](https://github.com/JarbasHiveMind/HiveMind-core). You type a command,
and the server's answer shows as text. It needs no microphone or speaker.

![HiveMind CLI terminal](./cli_terminal.png)

## Install

Python 3.11 or later is necessary.

```bash
uv pip install --prerelease=allow HiveMind-cli
```

## Quickstart

On the server:

```bash
hivemind-core add-client --name my-cli --allow recognizer_loop:utterance
hivemind-core listen
```

On the client, with the access key and password that `add-client` printed:

```bash
hivemind-client --app hivemind-cli set-identity --key <access_key> --password <password> --host <server_address>
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

## Documentation

| Page | Content |
| :--- | :--- |
| [Getting started](docs/getting-started.md) | From an empty machine to the first answer |
| [Configuration](docs/configuration.md) | Command options and the identity file |
| [Usage](docs/usage.md) | Scripts, SSH and local network scan |
| [Architecture](docs/architecture.md) | What goes over the connection |
| [Troubleshooting](docs/troubleshooting.md) | Error messages and their repairs |
| [Development](docs/development.md) | Tests and CI |

For voice, use [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite),
[HiveMind-voice-relay](https://github.com/JarbasHiveMind/HiveMind-voice-relay) or
[HiveMind-voice-sat](https://github.com/JarbasHiveMind/HiveMind-voice-sat).

## License

Apache-2.0. See [LICENSE](LICENSE).

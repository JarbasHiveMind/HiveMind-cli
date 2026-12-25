# HiveMind CLI

<!-- agent-hint
covers: what HiveMind-cli is, how to install it and connect it to hivemind-core
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py, pyproject.toml
generated: no
verify: python3 docs/check_examples.py
see: docs/index.md
-->

`hivemind-cli` is a terminal client for [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core). You type a
command, and the CLI shows the answer of the server as text. It needs no microphone and no speaker.

![The HiveMind CLI logo: a terminal window above the words "command line chat"](./cli_terminal.png)

## Install

```bash
uv pip install --prerelease=allow HiveMind-cli
```

The prerelease is necessary because the stable release on PyPI, 0.4.1, is an older program with no `hivemind-cli`
command.

## Quickstart

On the server, with [hivemind-core installed](docs/getting-started.md):

```bash
hivemind-core add-client --name my-cli --allow recognizer_loop:utterance
hivemind-core listen
```

On the client, with the access key and password that `add-client` printed:

```bash
hivemind-client --app hivemind-cli set-identity --key <access_key> --password <password> --host <server_address>
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

The CLI opens a text screen. Type a command at the `Input >` line and press Enter. An answer shows as
`Mycroft > <text>`. The server needs an agent that gives the answers. The default agent of hivemind-core is
[OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) on the server machine.

## Documentation

| Page | What you get there |
| :--- | :--- |
| [Getting started](docs/getting-started.md) | A server, a client entry and the first answer |
| [Configuration](docs/configuration.md) | Command options, TLS and the identity file |
| [Usage](docs/usage.md) | Plain mode, pipes, the network scan and exit codes |
| [Architecture](docs/architecture.md) | The messages, the connection and the Python classes |
| [Troubleshooting](docs/troubleshooting.md) | The lines that the CLI prints and their repairs |
| [Development](docs/development.md) | Tests and CI |
| [HiveMind manual: CLI](https://jarbashivemind.github.io/HiveMind-community-docs/satellites/cli/) | The CLI in the context of the full HiveMind system |

For voice, use [hivemind-mic-satellite](https://github.com/JarbasHiveMind/hivemind-mic-satellite),
[HiveMind-voice-relay](https://github.com/JarbasHiveMind/HiveMind-voice-relay) or
[HiveMind-voice-sat](https://github.com/JarbasHiveMind/HiveMind-voice-sat).

## License

Apache-2.0. See [LICENSE](LICENSE).

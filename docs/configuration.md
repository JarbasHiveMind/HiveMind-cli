# Command options and identity

<!-- agent-hint
covers: the options of hivemind-cli and the identity file
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: for o in access-key password host port no-curses self-signed; do grep -q "\-\-$o" docs/configuration.md && grep -q "add_argument(\"--$o\"" hivemind_cli_terminal/__main__.py || exit 1; done
see: usage.md
-->

This page lists the settings of `hivemind-cli`.

## Options

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--access-key` | none, necessary | Access key of the client |
| `--password` | identity file | Password of the client |
| `--host` | none | Server address with `ws://` or `wss://`. Without it, the CLI offers a [network scan](usage.md). |
| `--port` | 5678 | Server port. The port in the identity file has no effect. |
| `--no-curses` | off | Read lines from standard input and print the answers |
| `--self-signed` | off | Accept a self-signed TLS certificate |

The CLI sends commands with the language `en-us`. No option changes it.

## Identity file

`hivemind-client --app hivemind-cli set-identity` writes `~/.config/hivemind/hivemind-cli/_identity.json`.
With the password there, you can omit `--password`, which also keeps it out of your shell history.

You can also connect without `set-identity`: give `--access-key` and `--password`. The CLI creates its keys in the same
directory.

Each access key belongs to one device. The server pins the key of the first device that connects with it. Add one client
for each device.

## TLS

With `wss://`, the CLI examines the certificate. `--self-signed` stops that examination. Use `ws://` only on a network
that you trust.

---
[← Getting started](getting-started.md) · [Home](index.md) · [Next →](usage.md)

# Command options and identity

<!-- agent-hint
covers: the options of hivemind-cli, the server address, TLS and the identity file
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: usage.md
-->

This page lists the settings of `hivemind-cli`. All settings are command options or values in the identity file.

## Options

| Option | Default | Effect |
| :--- | :--- | :--- |
| `--access-key` | required | Access key of the client |
| `--password` | none | Password of the client. Without it, the CLI reads the identity file. |
| `--host` | none | Server address with `ws://` or `wss://`. Without it, the CLI offers a [network scan](usage.md#find-a-server-on-the-network). |
| `--port` | `5678` | Server port for `--host`. A scan uses the port that the server announces. |
| `--no-curses` | off | Read lines from standard input and print the answers |
| `--self-signed` | off | Accept a self-signed TLS certificate |

The CLI sends each command with the language `en-us`. No option changes it.

## Server address

Give the protocol and the address in `--host`, and give the port in `--port`:

```bash
hivemind-cli --access-key <access_key> --host ws://<server_address> --port 5678
```

The CLI does not use the port or the address that the identity file holds.

## TLS

Use `wss://` for a server with TLS, and `ws://` for a server without TLS. A default `hivemind-core` has no TLS.

With `wss://`, the CLI examines the certificate. `--self-signed` stops that examination. When a `wss://` server does
not answer with TLS in 10 seconds, the CLI stops with an error.

## Identity file

`hivemind-client --app hivemind-cli set-identity` writes `~/.config/hivemind/hivemind-cli/_identity.json`. With the
password there, you can omit `--password`, which also keeps it out of your shell history. The file holds the password
as plain text.

If that file does not exist and the shared file `~/.config/hivemind/_identity.json` exists, the CLI reads the shared
file. A variable `XDG_CONFIG_HOME` replaces `~/.config` in these paths.

You can also connect without `set-identity`: give `--access-key` and `--password`. When there is no shared file, the
CLI keeps its key files and the pinned server key in `~/.config/hivemind/hivemind-cli/`.

The server pins the key of the first identity that connects with an access key. Add one client for each application on
each device.

---
[← Getting started](getting-started.md) · [Home](index.md) · [Next →](usage.md)

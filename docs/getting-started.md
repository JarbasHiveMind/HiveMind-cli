# Get the first answer

<!-- agent-hint
covers: the path from an empty machine to an answer in hivemind-cli against a local hivemind-core
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: configuration.md
-->

This page starts a server, adds a client, stores the identity and connects. The server and the client can be the same
machine. In that case, use `127.0.0.1` as the server address.

## 1. Install the server

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
```

The prerelease is necessary because the stable release of `hivemind-core` has no `add-client --allow` option.

`hivemind-core` sends commands to an OpenVoiceOS message bus at `127.0.0.1:8181`. To get answers, run
[OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) with its skills on the server machine. Without it, the CLI
connects, but the server refuses each command.

## 2. Add a client

A client can send no message type until you permit it.

```bash
hivemind-core add-client --name my-cli --allow recognizer_loop:utterance
```

The output holds these lines:

```text
Node ID: <node_id>
Admin Privileges: False
Friendly Name: my-cli
Access Key: <access_key>
Password: <password>
Allowed Message Types: recognizer_loop:utterance
```

## 3. Start the server

```bash
hivemind-core listen
```

By default, the server listens on port 5678 without TLS. The log holds the line `ws listener started`.

## 4. Install the CLI

If you install the CLI on the server machine, use another terminal and another folder. `uv venv` creates `.venv` in the
current folder.

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow HiveMind-cli
```

The prerelease is necessary because the stable release of `HiveMind-cli` has no `hivemind-cli` command. The install
also gives the `hivemind-client` command.

## 5. Store the identity

Use the app name `hivemind-cli`.

```bash
hivemind-client --app hivemind-cli set-identity \
  --key <access_key> --password <password> --host <server_address>
```

The output ends with `identity saved:` and the path of the file, `~/.config/hivemind/hivemind-cli/_identity.json`.

The CLI takes the password from this file. It does not take the access key or the server address from it. Give
`--access-key` and `--host` on each start.

## 6. Connect

```bash
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

The CLI opens a text screen with the title `=== JarbasCursesTerminalV0.5 ===` and an `Input >` line. Type a command
and press Enter. The screen shows your command and then the answer:

```text
You > <your command>
Mycroft > <answer>
```

To stop, press Ctrl+C.

---
[Home](index.md) · [Next →](configuration.md)

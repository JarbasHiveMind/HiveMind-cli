# Get the first answer

<!-- agent-hint
covers: the path from an empty machine to an answer in hivemind-cli against a local hivemind-core
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: grep -q 'allow recognizer_loop:utterance' docs/getting-started.md && grep -q '"recognizer_loop:utterance"' hivemind_cli_terminal/__init__.py
see: configuration.md
-->

This page starts a server, adds a client, stores the identity and connects. The server and the client can be the same
machine. In that case, use `127.0.0.1` as the server address. Both need Python 3.11 or later.

## 1. Install the server

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
```

`hivemind-core` sends commands to an OpenVoiceOS message bus at `127.0.0.1:8181`. To get answers, run
[OpenVoiceOS](https://github.com/OpenVoiceOS/ovos-core) with its skills on the server machine. The CLI connects without
it.

## 2. Add a client

A new client may send nothing until you permit message types.

```bash
hivemind-core add-client --name my-cli --allow recognizer_loop:utterance
```

The output ends with these lines:

```text
Node ID: 1
Friendly Name: my-cli
Access Key: <access_key>
Password: <password>
Allowed Message Types: recognizer_loop:utterance
```

## 3. Start the server

```bash
hivemind-core listen
```

The server listens on port 5678. The log ends with `ws listener started`.

## 4. Install the CLI

```bash
uv venv && source .venv/bin/activate
uv pip install --prerelease=allow HiveMind-cli
```

## 5. Store the identity

Use the app name `hivemind-cli`.

```bash
hivemind-client --app hivemind-cli set-identity \
  --key <access_key> --password <password> --host <server_address>
```

The last line of the output is:

```text
identity saved: /home/<user>/.config/hivemind/hivemind-cli/_identity.json
```

The CLI takes the password from this file. You must give `--access-key` and `--host` on each start.

## 6. Connect

```bash
hivemind-cli --access-key <access_key> --host ws://<server_address>
```

The CLI opens a text screen with an `Input >` line. Type a command and press Enter:

```text
=== JarbasCursesTerminalV0.5 ===
You > what time is it
Mycroft > Hello from the test responder.
```

The answer in this example comes from a test program on the message bus. With OpenVoiceOS, the skill gives the answer.

Press Ctrl-C to stop. Python prints a `KeyboardInterrupt` traceback when it stops.

---
[Home](index.md) · [Next →](configuration.md)

# Troubleshooting

<!-- agent-hint
covers: the error messages of hivemind-cli and their repairs
source: hivemind_cli_terminal/__main__.py
generated: no
verify: grep -q 'Invalid host, please specify a protocol' docs/troubleshooting.md && grep -q 'Invalid host, please specify a protocol' hivemind_cli_terminal/__main__.py
see: development.md
-->

Find the message that you see.

## `Invalid host, please specify a protocol`

`--host` has no `ws://` or `wss://` at the start. Add one.

## `NodeIdentity not set`

The CLI has no password. Run `set-identity` with `--app hivemind-cli`, or give `--password`.

## `HiveMind refused this identity: handshake failure: InvalidTag`

The password is wrong for this access key. The CLI tries three times and stops.

## `client Noise static key contradicts the pinned key`

A different device, or a device with a new home directory, uses this access key. Add a new client for it, or clear the
pin on the server:

```bash
hivemind-core reset-noise-pin <node_id>
```

## The server key changed

The CLI pins the server key at the first connection. After a new installation of the server, run:

```bash
hivemind-client --app hivemind-cli forget-server
```

## `CERTIFICATE_VERIFY_FAILED`

The server has a self-signed certificate. Add `--self-signed`.

## Connection refused or no connection

Make sure that `hivemind-core listen` runs, that `--port` is correct and that the firewall of the server permits the
port.

## No answer

1. Make sure that the client may send `recognizer_loop:utterance`. On the server:
   `hivemind-core allow-msg recognizer_loop:utterance <node_id>`.
2. Make sure that OpenVoiceOS runs on the server and has a skill for the command.
3. Read the server log. It names each message that it refuses.

## The screen is wrong over SSH

Set the terminal type, or use plain mode:

```bash
TERM=xterm-256color hivemind-cli --access-key <access_key> --host ws://127.0.0.1
```

---
[← Architecture](architecture.md) · [Home](index.md) · [Next →](development.md)

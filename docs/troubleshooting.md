# Troubleshooting

<!-- agent-hint
covers: the lines that hivemind-cli prints and their repairs
source: hivemind_cli_terminal/__init__.py, hivemind_cli_terminal/__main__.py
generated: no
verify: python3 docs/check_examples.py
see: development.md
-->

Find the line that you see. The server commands on this page need the client ID. `hivemind-core list-clients` on the
server shows it.

| Line | Section |
| :--- | :--- |
| `Invalid host, please specify a protocol` | [Server address](#the-server-address-has-no-protocol) |
| `no connection to <host>:<port> yet` | [No connection](#no-connection) |
| `connection error:` | [Connection error](#connection-error) |
| `no TLS connection to` | [TLS](#the-server-has-no-tls) |
| `HiveMind refused this client:` | [Refusal](#the-server-refuses-the-client) |
| `HiveMind denied` | [Denied message](#the-server-denies-a-message) |
| `not sent: there is no connection to HiveMind` | [Lost connection](#the-connection-is-lost) |
| `connection to HiveMind lost` | [Lost connection](#the-connection-is-lost) |
| `HiveMind closed the connection:` | [Lost connection](#the-connection-is-lost) |
| `connected to HiveMind again` | [Lost connection](#the-connection-is-lost) |
| `failed to connect:` | [Network scan](#the-scan-connects-to-no-server) |
| `Scan aborted and host not specified, exiting` | [Network scan](#the-scan-connects-to-no-server) |

## The server address has no protocol

`--host` has no `ws://` or `wss://` at the start. Add one.

## `NodeIdentity not set`

The CLI has no password. Run `set-identity` with `--app hivemind-cli`, or give `--password`.

## No connection

The CLI continues to try. Press Ctrl+C to stop it.

1. Make sure that `hivemind-core listen` runs.
2. Make sure that `--port` is correct, and that `--host` holds no port.
3. Make sure that the firewall of the server permits the port.

## Connection error

The line ends with the cause. With `--host`, the CLI continues to try. Press Ctrl+C to stop it.

- `CERTIFICATE_VERIFY_FAILED` shows that the CLI does not accept the certificate of the server. For a self-signed
  certificate, add `--self-signed`.
- For another cause, for example a host name that does not resolve, correct the address in `--host` or the network.
  See [No connection](#no-connection).

## The server has no TLS

The address starts with `wss://`, and the server does not answer with TLS. Use `ws://`.

## The server refuses the client

The CLI prints the reason and stops with exit code `1`. When the refusal comes during a session, the line ends with
`Press Enter to stop.`

| Reason | Repair |
| :--- | :--- |
| `invalid api key` | Copy the access key that `add-client` printed. A key is valid only for the server that made it. |
| `the password is wrong` | Copy the password that `add-client` printed, and give it with `--password` or `set-identity`. |
| `client Noise static key contradicts the pinned key` | Another application or an earlier installation used this access key. Add another client, or clear the pin. |
| `too many failed handshakes` | By default, the server refuses a key after 5 failed handshakes in 60 seconds. Correct the cause, wait 60 seconds and start again. With a correct password, another application that uses the key can be the cause. |
| `does not match the pinned key` | The server key changed. See below. |

To clear the pin of a client, run this command on the server. The server then accepts the next identity that connects.

```bash
hivemind-core reset-noise-pin <client id>
```

From the second start of the CLI, a server can give another reason for the same fault, for example `invalid message`.

The CLI pins the server key at the first connection. When you install the server again, its key changes. Only in that
case, remove the old pin on the client. Give the address and the port that you use with the CLI:

```bash
hivemind-client --app hivemind-cli forget-server --host <server_address> --port <port>
```

If you did not install or replace the server, another machine can be at that address.

## The server denies a message

The line shows the message type. For a type that the client may not send, the line also shows the command to permit it.
Run it on the server:

```bash
hivemind-core allow-msg recognizer_loop:utterance <client id>
```

You do not have to connect again. For another cause, the line shows the reason of the server. For example, the server
refuses each command while it has no connection to the OpenVoiceOS message bus. The CLI prints each different line one
time.

## The connection is lost

The CLI tries to connect again by itself. When the server gives a reason for the loss, the line shows it. The CLI
does not send a command that you type in that time, and prints
`not sent: there is no connection to HiveMind`. Type the command again after `connected to HiveMind again`.

## No answer

1. Make sure that OpenVoiceOS runs on the server and has a skill for the command.
2. Read the server log.
3. In a pipe, keep the input open. See [Commands from a pipe](usage.md#commands-from-a-pipe).

## The scan connects to no server

`Scan aborted and host not specified, exiting` shows that the answer to the question did not start with `y`. When the
scan finds no server, or each connection fails, give `--host`. The [network scan](usage.md#find-a-server-on-the-network)
section tells what the scan needs.

## The screen is wrong over SSH

Set the terminal type, or add `--no-curses`:

```bash
TERM=xterm-256color hivemind-cli --access-key <access_key> --host ws://<server_address>
```

---
[← Architecture](architecture.md) · [Home](index.md) · [Next →](development.md)

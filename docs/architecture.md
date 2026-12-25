# Messages, connection and classes

<!-- agent-hint
covers: the messages that the CLI sends and shows, the connection steps and the Python classes
source: hivemind_cli_terminal/__init__.py, hivemind_cli_terminal/__main__.py
generated: no
verify: python3 docs/check_examples.py
see: troubleshooting.md
-->

This page is for people who want to write their own client, or use the terminal classes from Python.

## Messages

```mermaid
sequenceDiagram
    participant C as hivemind-cli
    participant S as hivemind-core
    participant O as OpenVoiceOS
    C->>S: recognizer_loop:utterance
    S->>O: the same message, if the client may send it
    O->>S: speak
    S->>C: speak
```

| Direction | Message type | What the CLI does |
| :--- | :--- | :--- |
| to the server | `recognizer_loop:utterance` | Sends each command that you type |
| from the server | `speak` | Shows the text in `data["utterance"]` |
| from the server | `hive.policy.denied` | Shows why the server refused a message |

A command goes as `{"utterances": [text], "lang": "en-us"}` with the context `{"destination": "hive"}`.

## Connection

The CLI uses `HiveMessageBusClient` from
[hivemind-bus-client](https://github.com/JarbasHiveMind/hivemind-websocket-client). The library does the handshake,
the encryption, the server key pin and the reconnection after a loss. The `Client` class of the CLI is a subclass
that keeps the reason of a closed connection.

1. For `wss://`, the CLI examines that the server answers with TLS.
2. The client does the handshake.
3. The CLI sends two WebSocket pings and waits for the answers. A server can refuse a client after the handshake, and
   these pings let the refusal arrive first.

The result of these steps and of the session is one of these:

- When the server is down, the CLI prints a line and continues to try.
- When the server refuses the client, the CLI prints the reason and stops.
- After a lost connection, the client connects again. The CLI prints one line for the loss and one line when the
  connection is back.

A network scan tries each server with one handshake retry, and then goes to the next server.

## Python classes

`JarbasCliTerminal` is the plain interface. `JarbasCursesTerminal` is a subclass with the full screen interface. When
`curses` is not available, both names are the plain class. The constructor connects. `run()` reads typed lines.

| Parameter | Default | Effect |
| :--- | :--- | :--- |
| `access_key` | `None` | Access key of the client |
| `host` | `"wss://127.0.0.1"` | Server address with the protocol |
| `port` | `5678` | Server port |
| `password` | `None` | Password of the client. `None` reads the identity. |
| `self_signed` | `False` | Accept a self-signed TLS certificate |
| `lang` | `"en-us"` | Language that each command carries |
| `bus` | `None` | A connected client that the terminal uses as it is |
| `identity` | `None` | A `NodeIdentity`. `None` uses the identity of the app `hivemind-cli`. |
| `handshake_max_retries` | `None` | `None` waits for a server that is down. A number sets a limit. |

The constructor raises `ConnectionError` when the server refuses the client or a `wss://` server has no TLS. It raises
`RuntimeError` when there is no password, or when a retry limit ends with no handshake.

| Method | What it does |
| :--- | :--- |
| `say(utterance)` | Sends one command |
| `ask(utterance)` | Sends one command, or prints a line when there is no connection. After the server refuses the client, it raises `ConnectionError`, and `run()` passes that error on. |
| `speak(utterance)` | Shows one answer. Override it to use the answers in your program. |
| `notice(text)` | Shows one line about the connection or about a refused message |

## Your own client

A client of this kind does four things:

1. Create `HiveMessageBusClient` with the server address, the access key, the password and a `NodeIdentity` that has
   the name of your application. Then call `connect()`.
2. Register a handler with `on_mycroft("speak", handler)`.
3. Send `Message("recognizer_loop:utterance", {"utterances": [text], "lang": "en-us"})` with `emit()`.
4. Do step 3 for each command.

`hivemind_cli_terminal/__main__.py` reads the command options and runs the scan.

---
[← Usage](usage.md) · [Home](index.md) · [Next →](troubleshooting.md)

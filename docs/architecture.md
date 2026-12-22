# What goes over the connection

<!-- agent-hint
covers: the message that the CLI sends, the message that it shows, and the classes
source: hivemind_cli_terminal/__init__.py
generated: no
verify: grep -q 'on_mycroft("speak"' hivemind_cli_terminal/__init__.py && grep -q 'JarbasCursesTerminal' docs/architecture.md
see: development.md
-->

This page is for people who want to write their own client. The CLI is a small example.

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

The CLI uses `HiveMessageBusClient` from
[hivemind-bus-client](https://github.com/JarbasHiveMind/HiveMind-websocket-client). The library does the handshake, the
encryption and the server key pin. A client does four things:

1. Create `HiveMessageBusClient` with the access key and password, and call `connect()`.
2. Register a handler with `on_mycroft("speak", handler)`. The text is in `message.data["utterance"]`.
3. Send `Message("recognizer_loop:utterance", {"utterances": [text], "lang": "en-us"})` with `emit()`.
4. Do step 3 for each new line.

`JarbasCliTerminal` does this with `input()` and `print()`. `JarbasCursesTerminal` is a subclass with three windows:
a title, the conversation and the input line. `hivemind_cli_terminal/__main__.py` reads the options.

---
[← Usage](usage.md) · [Home](index.md) · [Next →](troubleshooting.md)

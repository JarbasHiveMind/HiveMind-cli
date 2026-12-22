# Scripts, SSH and the network scan

<!-- agent-hint
covers: plain mode with pipes, curses fallback and the local network scan
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: grep -q 'sleep 10' docs/usage.md && grep -q 'utterance = input()' hivemind_cli_terminal/__init__.py
see: architecture.md
-->

This page shows the CLI without the full screen interface.

## Plain mode

`--no-curses` prints `ask mycroft:` and then reads one command for each line. An answer shows as ` Mycroft: <text>`.
Use it over a limited terminal or in a script. When the Python `curses` module is not available, the CLI prints a
warning and uses plain mode.

## Commands from a pipe

The CLI stops when its input ends, before the answer arrives. Keep the input open for the time that the answer needs:

```bash
(echo "what time is it"; sleep 10) | hivemind-cli \
  --access-key <access_key> --host ws://127.0.0.1 --no-curses 2>/dev/null
```

At the end of the input, Python prints an `EOFError` traceback to standard error. The `2>/dev/null` part hides it, and
also hides other errors.

To keep the CLI running between logins, start it in `tmux` or `screen`.

## Find a server on the network

Without `--host`, the CLI asks:

```text
You did not specify a host to connect
scan for node and attempt to connect? y/n:
```

Answer `n` to stop. The CLI exits with status 2.

The scan does not give your password to the server that it finds
([issue 46](https://github.com/JarbasHiveMind/HiveMind-cli/issues/46)). Give `--host`.

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](architecture.md)

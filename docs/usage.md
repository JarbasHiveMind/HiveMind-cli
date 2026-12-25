# Plain mode, pipes and the network scan

<!-- agent-hint
covers: the two interfaces, pipes, the local network scan and exit codes
source: hivemind_cli_terminal/__main__.py, hivemind_cli_terminal/__init__.py
generated: no
verify: python3 docs/check_examples.py
see: architecture.md
-->

This page shows how to use the CLI in a terminal, in a script and without a known server address.

## Full screen interface

By default, the CLI shows a title line, the conversation and an `Input >` line. Your commands show as `You > <text>`,
and answers show as `Mycroft > <text>`. After the screen opens, lines about the connection show in the conversation.
This interface does not send an empty line.

## Plain mode

`--no-curses` prints `ask mycroft:` and then reads one command for each line. An answer shows as ` Mycroft: <text>`.
Use it over a limited terminal or in a script. Lines about the connection go to standard error.

When the Python `curses` module is not available, the CLI prints `WARNING: curses interface not available` and uses
plain mode.

```bash
hivemind-cli --access-key <access_key> --host ws://<server_address> --no-curses
```

## Commands from a pipe

In plain mode, the CLI stops with exit code `0` when its input ends. The full screen interface does not stop at the
end of the input, so use `--no-curses` with a pipe. The CLI does not wait for the answers. Keep the input open for the
time that the connection and the answer need:

```bash
(echo "what time is it"; sleep 10) | hivemind-cli \
  --access-key <access_key> --host ws://<server_address> --no-curses
```

To keep the CLI in operation between logins, start it in `tmux` or `screen`.

## Find a server on the network

Without `--host`, the CLI asks:

```text
You did not specify a host to connect
scan for node and attempt to connect? y/n:
```

An answer that starts with `y` starts the scan. The CLI prints `Found HiveMind node:` with the address and tries to
connect. When a connection fails, it prints `failed to connect:` with the reason and tries the next server. It keeps
the first server that connects. When the scan ends without a connection, the CLI stops with exit code `2`.

Each server that the CLI tries gets your access key. On a network that you do not trust, give `--host`.

The scan finds only a server that announces itself. A default server announces itself with mDNS when
[HiveMind-presence](https://github.com/JarbasHiveMind/HiveMind-presence) is installed with it. mDNS needs the
`zeroconf` package on both machines:

```bash
# on the server, then start hivemind-core again
uv pip install --prerelease=allow hivemind-presence zeroconf
# on the client
uv pip install zeroconf
```

The prerelease is necessary because `hivemind-core` cannot import the stable release of `hivemind-presence`.

The scan uses `wss://` for a server that announces TLS, and `ws://` for other servers. With `hivemind-presence` older
than 0.0.8a1 on the client, an mDNS result has no TLS information. In that case, give `--host`.

## Exit codes

| Code | When |
| :--- | :--- |
| `0` | The input ends in plain mode, or you press Ctrl+C during a session |
| `1` | A fault stops the CLI: an address with no protocol, no password, a refusal or no TLS. Also Ctrl+C while the CLI connects to `--host`. |
| `2` | `--access-key` is missing, you decline the scan, or the scan connects to no server |

---
[← Configuration](configuration.md) · [Home](index.md) · [Next →](architecture.md)

import argparse
import logging
import sys

from hivemind_bus_client.exceptions import HiveMindException
from hivemind_presence import LocalDiscovery
from ovos_utils.log import LOG

from hivemind_cli_terminal import JarbasCliTerminal, JarbasCursesTerminal


def connect_to_hivemind(access_key=None,
                        host="ws://127.0.0.1",
                        port=5678,
                        password=None,
                        curses=False,
                        self_signed=False,
                        bus=None,
                        handshake_max_retries=None):
    """Return a terminal with a connection. Its run() reads the typed lines."""
    if curses:
        terminal = JarbasCursesTerminal(access_key,
                                        host=host,
                                        port=port,
                                        self_signed=self_signed,
                                        password=password,
                                        bus=bus,
                                        handshake_max_retries=handshake_max_retries)
    else:
        terminal = JarbasCliTerminal(access_key,
                                     host=host,
                                     port=port,
                                     self_signed=self_signed,
                                     password=password,
                                     bus=bus,
                                     handshake_max_retries=handshake_max_retries)
    return terminal


def _run(terminal):
    try:
        terminal.run()
    except KeyboardInterrupt:
        print()
    except ConnectionError as error:  # the server refused this client
        terminal.bus.close()
        sys.exit(f"Error: {error}")
    terminal.bus.close()


def main():
    # the terminal shows one line for each fault that the client logs
    LOG.set_level("CRITICAL")
    logging.getLogger("websocket").setLevel(logging.CRITICAL)

    parser = argparse.ArgumentParser()
    parser.add_argument("--access-key", help="access key", required=True)
    parser.add_argument("--password", help="password", default=None)
    parser.add_argument("--host", help="HiveMind host")
    parser.add_argument("--port", help="HiveMind port number (default 5678)", type=int, default=5678)
    parser.add_argument("--no-curses", help="do not use curses interface", action="store_true")
    parser.add_argument("--self-signed", help="accept self sigyned ssl certificates", action="store_true")

    args = parser.parse_args()

    if not args.host:
        print("You did not specify a host to connect")
        scan = input("scan for node and attempt to connect? y/n: ")
        if not scan.lower().startswith("y"):
            print("Scan aborted and host not specified, exiting")
            exit(2)
        scanner = LocalDiscovery()
        for node in scanner.scan():
            print("Found HiveMind node: ", node.address)
            scheme = "wss" if node.ssl else "ws"
            try:
                terminal = connect_to_hivemind(host=f"{scheme}://{node.host}",
                                               port=node.port,
                                               access_key=args.access_key,
                                               password=args.password,
                                               self_signed=args.self_signed,
                                               curses=not args.no_curses,
                                               handshake_max_retries=1)
            except Exception as e:
                print(f"failed to connect: {e}")
                continue
            scanner.stop()
            _run(terminal)
            return
        exit(2)
    elif not args.host.startswith("ws"):
        print("Invalid host, please specify a protocol")
        print(f"ws://{args.host} or wss://{args.host}")
        exit(1)
    try:
        terminal = connect_to_hivemind(host=args.host,
                                       port=args.port,
                                       access_key=args.access_key,
                                       password=args.password,
                                       self_signed=args.self_signed,
                                       curses=not args.no_curses)
    except KeyboardInterrupt:
        sys.exit(1)
    except (ConnectionError, RuntimeError, HiveMindException) as error:
        sys.exit(f"Error: {error}")
    _run(terminal)


if __name__ == '__main__':
    main()

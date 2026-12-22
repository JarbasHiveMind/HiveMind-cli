"""`hivemind-cli` without `--host` connects to a server that the scan finds.

The server is a real hivemind-core on the loopback interface. A stand-in
replaces the scan, so no test sends a packet to the network.
"""
import sys
import threading

from hivemind_bus_client.identity import NodeIdentity
from hivemind_presence.devices import AbstractDevice, HiveMindNode
from hivescope.topology import TopologyBuilder
from json_database import JsonStorage

import hivemind_cli_terminal
from hivemind_cli_terminal import __main__ as entry

ACCESS_KEY = "hivemind_cli_scan_key_00000000000000000"
PASSWORD = "hivemind_cli_scan_password"


def test_the_scan_connects_with_the_password(tmp_path, monkeypatch, capsys):
    builder = TopologyBuilder()
    master = builder.add_master("M0", use_loopback=True)
    master.register_satellite(key=ACCESS_KEY, password=PASSWORD,
                              allowed_types=["recognizer_loop:utterance", "speak"])
    builder.start_all()
    received, arrived = [], threading.Event()

    def on_utterance(message):
        received.append(message.data["utterances"])
        arrived.set()

    master.agent_protocol.bus.on("recognizer_loop:utterance", on_utterance)
    host, port = master.network_protocol.url.removeprefix("ws://").rstrip("/").split(":")

    class Scanner:
        stopped = 0

        def scan(self):
            yield HiveMindNode(AbstractDevice(host, port, "HiveMind-websocket"))

        def stop(self):
            Scanner.stopped += 1

    buses = []
    client = hivemind_cli_terminal.HiveMessageBusClient

    def build_client(*args, **kwargs):
        buses.append(client(*args, **kwargs))
        return buses[-1]

    typed = iter(["y", "hello hive"])

    def type_line(prompt=""):
        try:
            return next(typed)
        except StopIteration:
            raise SystemExit  # ends the terminal thread

    monkeypatch.setattr(hivemind_cli_terminal, "HiveMessageBusClient", build_client)
    monkeypatch.setattr(hivemind_cli_terminal, "NodeIdentity", lambda app_name: NodeIdentity(
        identity_file=JsonStorage(str(tmp_path / f"{app_name}.json"))))
    monkeypatch.setattr(entry, "LocalDiscovery", Scanner)
    monkeypatch.setattr("builtins.input", type_line)
    monkeypatch.setattr(sys, "argv", [
        "hivemind-cli", "--no-curses", "--access-key", ACCESS_KEY,
        "--password", PASSWORD])
    try:
        entry.main()
        assert arrived.wait(20), capsys.readouterr().out
    finally:
        for bus in buses:
            bus.close()
        builder.stop_all()
    assert received == [["hello hive"]]
    assert Scanner.stopped == 1

"""`hivemind-cli` without `--host` connects to a server that the scan finds.

The server is a real hivemind-core on the loopback interface. A stand-in
replaces the scan, so no test sends a packet to the network.
"""
import socket
import sys
import threading

import pytest
from hivemind_bus_client.identity import NodeIdentity
from hivemind_presence.devices import AbstractDevice, HiveMindNode
from hivescope.topology import TopologyBuilder
from json_database import JsonStorage

import hivemind_cli_terminal
from hivemind_cli_terminal import __main__ as entry

ACCESS_KEY = "hivemind_cli_scan_key_00000000000000000"
PASSWORD = "hivemind_cli_scan_password"


class Hive:
    """A hivemind-core on the loopback interface with one client."""

    def __init__(self, password=PASSWORD):
        self.builder = TopologyBuilder()
        master = self.builder.add_master("M0", use_loopback=True)
        master.register_satellite(key=ACCESS_KEY, password=password,
                                  allowed_types=["recognizer_loop:utterance", "speak"])
        self.builder.start_all()
        self.received, self.arrived = [], threading.Event()
        master.agent_protocol.bus.on("recognizer_loop:utterance", self.on_utterance)
        url = master.network_protocol.url.removeprefix("ws://").rstrip("/")
        self.address = tuple(url.split(":"))

    def on_utterance(self, message):
        self.received.append(message.data["utterances"])
        self.arrived.set()


@pytest.fixture
def start_hive():
    hives = []

    def start(**kwargs):
        hives.append(Hive(**kwargs))
        return hives[-1]

    yield start
    for hive in hives:
        hive.builder.stop_all()


@pytest.fixture
def scan(tmp_path, monkeypatch):
    """Run the CLI with a scan that finds the given addresses.

    Returns the clients that it made, and how many times the scan stopped.
    """
    buses, stops = [], []
    client = hivemind_cli_terminal.HiveMessageBusClient

    def build_client(*args, **kwargs):
        buses.append(client(*args, **kwargs))
        return buses[-1]

    def run(*addresses):
        class Scanner:
            def scan(self):
                for host, port in addresses:
                    yield HiveMindNode(AbstractDevice(host, port, "HiveMind-websocket"))

            def stop(self):
                stops.append(self)

        typed = iter(["y", "hello hive"])

        def type_line(prompt=""):
            try:
                return next(typed)
            except StopIteration:
                raise SystemExit  # ends the terminal thread

        monkeypatch.setattr(entry, "LocalDiscovery", Scanner)
        monkeypatch.setattr("builtins.input", type_line)
        # a daemon thread, so that a wait without an end fails the test
        cli = threading.Thread(target=entry.main, daemon=True)
        cli.start()
        cli.join(60)
        assert not cli.is_alive(), "the CLI still waits for a server"
        return buses, stops

    monkeypatch.setattr(hivemind_cli_terminal, "HiveMessageBusClient", build_client)
    monkeypatch.setattr(hivemind_cli_terminal, "NodeIdentity", lambda app_name: NodeIdentity(
        identity_file=JsonStorage(str(tmp_path / f"{app_name}.json"))))
    monkeypatch.setattr(sys, "argv", [
        "hivemind-cli", "--no-curses", "--access-key", ACCESS_KEY,
        "--password", PASSWORD])
    yield run
    for bus in buses:
        bus.close()


def test_the_scan_connects_with_the_password(start_hive, scan, capsys):
    hive = start_hive()
    _, stops = scan(hive.address)
    assert hive.arrived.wait(20), capsys.readouterr().out
    assert hive.received == [["hello hive"]]
    assert len(stops) == 1


@pytest.mark.parametrize("first", ["closed port", "other password"])
def test_a_failed_connection_leads_to_the_next_server(start_hive, scan, capsys, first):
    hive = start_hive()
    # bound and not listening: a connection is refused
    with socket.socket() as closed:
        closed.bind(("127.0.0.1", 0))
        if first == "closed port":
            address = closed.getsockname()
        else:
            other = start_hive(password="another_password")
            address = other.address
        buses, stops = scan(address, hive.address)
        assert hive.arrived.wait(20)
    assert hive.received == [["hello hive"]]
    assert capsys.readouterr().out.count("failed to connect: ") == 1
    assert len(stops) == 1
    if first == "other password":
        assert other.received == []
    # nothing continues to connect to the first server
    failed, connected = buses
    assert failed._stop_event.is_set()
    assert not connected._stop_event.is_set()

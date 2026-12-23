"""`hivemind-cli` tells the user about each fault in one line.

The server is a real hivemind-core on the loopback interface. Only the
keyboard is replaced.
"""
import logging
import socket
import sys
import threading
import time

import pytest
from hivemind_bus_client.identity import NodeIdentity
from hivescope.topology import TopologyBuilder
from json_database import JsonStorage
from ovos_utils.log import LOG

import hivemind_cli_terminal
from hivemind_cli_terminal import __main__ as entry

ACCESS_KEY = "hivemind_cli_fault_key_0000000000000000"
PASSWORD = "hivemind_cli_fault_password"
QUESTION = "recognizer_loop:utterance"


@pytest.fixture
def start_hive():
    builders = []

    def start(allowed=(QUESTION, "speak")):
        builder = TopologyBuilder()
        master = builder.add_master("M0", use_loopback=True)
        master.register_satellite(key=ACCESS_KEY, password=PASSWORD,
                                  allowed_types=list(allowed))
        builder.start_all()
        builders.append(builder)
        master.port = int(master.network_protocol.url.rstrip("/").rsplit(":", 1)[1])
        master.stop_server = lambda: (builders.remove(builder), builder.stop_all())
        return master

    yield start
    for builder in builders:
        builder.stop_all()


@pytest.fixture
def cli(tmp_path, monkeypatch, capsys):
    """Run the CLI with typed lines. Returns the exit code and the output.

    A step is a line, or a function that runs before the next line. After the
    last step comes the end of the input.
    """
    buses, opened = [], []

    class Client(hivemind_cli_terminal.HiveMessageBusClient):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            buses.append(self)

        def on_open(self, *args):
            opened.append(1)
            super().on_open(*args)

    monkeypatch.setattr(hivemind_cli_terminal, "HiveMessageBusClient", Client)
    monkeypatch.setattr(hivemind_cli_terminal, "NodeIdentity", lambda app_name: NodeIdentity(
        identity_file=JsonStorage(str(tmp_path / f"{app_name}.json"))))
    websocket_log = logging.getLogger("websocket")
    levels = LOG.level, websocket_log.level

    def run(port, *steps, password=PASSWORD, scheme="ws", timeout=60):
        steps = iter(steps)
        codes = []

        def type_line(prompt=""):
            for step in steps:
                if isinstance(step, str):
                    return step
                step()
            raise EOFError

        def command():
            try:
                entry.main()
                codes.append(0)
            except SystemExit as end:
                # Python prints a text and exits with code 1
                print(end.code)
                codes.append(1 if isinstance(end.code, str) else end.code)

        monkeypatch.setattr("builtins.input", type_line)
        monkeypatch.setattr(sys, "argv", [
            "hivemind-cli", "--no-curses", "--access-key", ACCESS_KEY,
            "--password", password, "--host", f"{scheme}://127.0.0.1",
            "--port", str(port)])
        # a daemon thread, so that a wait without an end fails the test
        thread = threading.Thread(target=command, daemon=True)
        thread.start()
        thread.join(timeout)
        shown = capsys.readouterr()
        assert not thread.is_alive(), f"the CLI did not end: {shown}"
        assert codes, "the CLI ended with a traceback"
        return codes[0], shown.out + shown.err

    run.buses, run.opened = buses, opened
    yield run
    for bus in buses:
        bus.close()
    LOG.set_level(levels[0])
    websocket_log.setLevel(levels[1])


def _until(condition, timeout=15):
    end = time.monotonic() + timeout
    while not condition() and time.monotonic() < end:
        time.sleep(0.02)
    assert condition()


def test_a_denied_question_names_the_command_once(start_hive, cli):
    hive = start_hive(allowed=["speak"])
    denials = []

    def listen():
        cli.buses[0].on_mycroft("hive.policy.denied", denials.append)

    code, shown = cli(hive.port, listen, "one", lambda: _until(lambda: len(denials) == 1),
                      "two", lambda: _until(lambda: len(denials) == 2))
    assert code == 0
    assert shown.count("HiveMind denied 'recognizer_loop:utterance'") == 1
    assert shown.count("hivemind-core allow-msg recognizer_loop:utterance <client id>") == 1


def test_a_question_with_no_connection_does_not_stop_the_cli(start_hive, cli):
    hive = start_hive()

    def stop():
        hive.stop_server()
        _until(lambda: not cli.buses[0].connected_event.is_set())

    code, shown = cli(hive.port, stop, "first", "second")
    assert code == 0  # the end of the input, not of the server
    assert shown.count("not sent: there is no connection to HiveMind") == 2
    assert "Traceback" not in shown


def test_a_refusal_during_the_session_ends_with_an_error(start_hive, cli):
    hive = start_hive()
    code, shown = cli(hive.port, lambda: cli.buses[0].latch_refusal("invalid api key"),
                      "question")
    assert code == 1
    assert "Error: HiveMind refused this client: invalid api key." in shown
    assert "Traceback" not in shown


def test_a_wrong_password_stops_the_cli_and_names_the_wait(start_hive, cli):
    hive = start_hive()
    for _ in range(8):
        cli.opened.clear()
        code, shown = cli(hive.port, password="another_password")
        assert code == 1
        assert "Traceback" not in shown
        assert len(shown.splitlines()) == 1, shown
        if "too many failed handshakes" in shown:
            break
        assert "the password is wrong" in shown
        # the client can connect again before the CLI reads the cause
        assert len(cli.opened) <= 2
    assert "wait 60 seconds" in shown


def test_a_server_with_no_tls_is_named(cli, monkeypatch):
    monkeypatch.setattr(hivemind_cli_terminal, "TLS_TIMEOUT", 1, raising=False)
    # accepts the connection and never answers, as a server with no TLS does
    with socket.create_server(("127.0.0.1", 0)) as server:
        code, shown = cli(server.getsockname()[1], scheme="wss", timeout=20)
    assert code == 1
    assert "no TLS connection to wss://127.0.0.1" in shown
    assert "use ws://" in shown
    assert len(shown.splitlines()) == 1

"""`hivemind-cli` tells the user about each fault in one line.

The server is a real hivemind-core on the loopback interface. Only the
keyboard is replaced.
"""
import itertools
import logging
import os
import pty
import re
import socket
import subprocess
import sys
import threading
import time

import pytest
from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from hivescope.topology import TopologyBuilder
from json_database import JsonStorage
from ovos_utils.fakebus import FakeBus
from ovos_utils.log import LOG

import hivemind_cli_terminal
from hivemind_cli_terminal import __main__ as entry

ACCESS_KEY = "hivemind_cli_fault_key_0000000000000000"
PASSWORD = "hivemind_cli_fault_password"
QUESTION = "recognizer_loop:utterance"


@pytest.fixture
def start_hive():
    builders = []

    def start(allowed=(QUESTION, "speak"), port=0):
        builder = TopologyBuilder()
        master = builder.add_master("M0", use_loopback=True)
        master.network_protocol.port = port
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
    buses, opened, accepted, retries = [], [], [], []

    class Client(hivemind_cli_terminal.Client):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            buses.append(self)

        def on_open(self, *args):
            opened.append(1)
            super().on_open(*args)

        def server_answers(self):
            answers = super().server_answers()
            if answers:
                accepted.append(1)
            return answers

        def wait_for_handshake(self, *args, **kwargs):
            retries.append(kwargs.get("max_retries"))
            super().wait_for_handshake(*args, **kwargs)

    monkeypatch.setattr(hivemind_cli_terminal, "Client", Client)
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
    run.accepted, run.retries = accepted, retries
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
    for attempt in range(8):
        cli.opened.clear()
        code, shown = cli(hive.port, password="another_password")
        assert code == 1
        assert "Traceback" not in shown
        assert len(shown.splitlines()) == 1, shown
        if attempt and "too many failed handshakes" in shown:
            break
        assert "the password is wrong" in shown
        # the client can connect again before the CLI reads the cause
        assert len(cli.opened) <= 2
    assert "wait 60 seconds" in shown
    # more retries would keep a user without a server waiting for its line
    assert set(cli.retries) == {1}


def test_a_server_with_no_tls_is_named(cli, monkeypatch):
    monkeypatch.setattr(hivemind_cli_terminal, "TLS_TIMEOUT", 1, raising=False)
    # accepts the connection and never answers, as a server with no TLS does
    with socket.create_server(("127.0.0.1", 0)) as server:
        code, shown = cli(server.getsockname()[1], scheme="wss", timeout=20)
    assert code == 1
    assert "no TLS connection to wss://127.0.0.1" in shown
    assert "use ws://" in shown
    assert len(shown.splitlines()) == 1


def _close_each_session(hive, code, *reasons):
    """Let the server close each connection at the end of its handshake.

    Returns a function that ends this.
    """
    protocol = hive.hm_protocol
    finish = protocol._finish_noise_handshake
    reasons = itertools.cycle(reasons)
    protocol._finish_noise_handshake = lambda client: client.disconnect(code, next(reasons))
    return lambda: setattr(protocol, "_finish_noise_handshake", finish)


def _disconnect(hive, code, reason):
    for connection in list(hive.hm_protocol.clients.values()):
        connection.disconnect(code, reason)


def test_an_access_key_of_another_application_gets_the_reason_and_the_repair(
        start_hive, cli, tmp_path, capsys):
    hive = start_hive()
    other = HiveMessageBusClient(
        ACCESS_KEY, host="ws://127.0.0.1", port=hive.port, password=PASSWORD,
        identity=NodeIdentity(identity_file=JsonStorage(str(tmp_path / "other" / "id.json"))))
    try:
        other.connect(FakeBus(), handshake_max_retries=1)
        _until(hive.connected_peers)
    finally:
        other.close()
    capsys.readouterr()  # the log of the other application

    # the server gives other reasons from the second start: the client then
    # knows the key of the server, and starts with KKpsk0
    for start in range(4):
        cli.opened.clear()
        code, shown = cli(hive.port, "question")
        assert code == 1
        assert "hivemind-core reset-noise-pin <client id>" in shown
        assert "a new access key" in shown
        assert len(shown.splitlines()) == 1, shown
        assert len(cli.opened) <= 2
        if start == 0:
            assert "client Noise static key contradicts the pinned key" in shown
            assert "password" not in shown


@pytest.mark.parametrize("reasons", [
    ["not on this server"], ["not on this server", "invalid message"], [""]])
def test_a_second_refusal_stops_the_cli(start_hive, cli, reasons):
    hive = start_hive()
    _close_each_session(hive, 1008, *reasons)
    code, shown = cli(hive.port, "question")
    assert code == 1
    expected = "; ".join(reasons) or "the server gave no reason"
    assert f"Error: HiveMind refused this client: {expected}. Check" in shown
    assert len(shown.splitlines()) == 1, shown
    assert len(cli.opened) == 2


def test_a_reason_that_can_pass_is_shown_until_the_server_accepts(start_hive, cli):
    hive = start_hive()
    accept = _close_each_session(hive, 1011, "client database unavailable")

    def repair():
        _until(lambda: len(cli.opened) >= 2, 30)
        accept()

    threading.Thread(target=repair, daemon=True).start()
    code, shown = cli(hive.port)
    assert code == 0
    assert shown.count("HiveMind closed the connection: 'client database "
                       "unavailable'. The client tries to connect again.") == 1
    assert shown.count("ask mycroft:") == 1


@pytest.mark.parametrize("reason, line", [
    ("", "connection to HiveMind lost, the client tries to connect again."),
    ("maintenance", "HiveMind closed the connection: 'maintenance'. "
                    "The client tries to connect again."),
])
def test_a_lost_connection_and_the_new_one_are_shown(start_hive, cli, reason, line):
    hive = start_hive()
    heard = threading.Event()
    hive.agent_protocol.bus.once(QUESTION, lambda message: heard.set())

    def drop():
        cli.buses[0].retry = 0.1
        _disconnect(hive, 1011, reason)
        _until(lambda: len(cli.opened) == 2)
        _until(cli.buses[0].handshake_event.is_set)
        time.sleep(1)  # the line comes after the answer of the server

    code, shown = cli(hive.port, drop, "question", lambda: heard.wait(15))
    assert code == 0
    assert heard.is_set()
    assert [shown.count(text) for text in (line, "connected to HiveMind again")] == [1, 1]
    assert shown.index(line) < shown.index("connected to HiveMind again")


def test_a_refusal_counts_from_the_last_answer_of_the_server(start_hive, cli):
    hive = start_hive()
    heard = threading.Event()
    hive.agent_protocol.bus.once(QUESTION, lambda message: heard.set())

    def drop():
        cli.buses[0].retry = 0.1
        connections = len(cli.accepted)
        _disconnect(hive, 1008, "invalid message")
        _until(lambda: len(cli.accepted) > connections)

    code, shown = cli(hive.port, drop, drop, "question", lambda: heard.wait(15))
    assert code == 0, shown
    assert heard.is_set()
    assert "refused" not in shown


def test_a_key_that_the_server_removes_is_a_refusal(start_hive, cli):
    hive = start_hive()

    def remove():
        cli.buses[0].retry = 0.1
        hive.hm_protocol.db.delete_client(ACCESS_KEY)
        _disconnect(hive, 1000, "")
        _until(lambda: cli.buses[0]._auth_rejected)
        time.sleep(0.5)

    code, shown = cli(hive.port, remove, "question")
    assert code == 1
    assert shown.count("the client tries to connect again.") == 1
    assert shown.count("Press Enter to stop.") == 1
    assert "'invalid api key'" not in shown


def test_the_cli_waits_for_a_server_that_starts_later(start_hive, cli, monkeypatch):
    with socket.create_server(("127.0.0.1", 0)) as unused:
        port = unused.getsockname()[1]
    notice = hivemind_cli_terminal.JarbasCliTerminal.notice

    def notice_and_start(self, text):
        notice(self, text)
        if text.startswith("no connection"):
            start_hive(port=port)

    monkeypatch.setattr(hivemind_cli_terminal.JarbasCliTerminal, "notice", notice_and_start)
    code, shown = cli(port)
    assert code == 0
    assert shown.count(f"no connection to ws://127.0.0.1:{port} yet") == 1
    assert "ask mycroft:" in shown


def test_enter_stops_the_curses_interface_after_a_refusal(start_hive, tmp_path):
    """The CLI runs in a real terminal of its own."""
    hive = start_hive()
    screen, terminal = pty.openpty()
    shown = []

    def read():
        try:
            while data := os.read(screen, 4096):
                shown.append(data.decode(errors="replace"))
        except OSError:  # the CLI ended
            pass

    def text():
        # without the control sequences and the line ends of the screen
        return re.sub(r"\x1b[\[(][0-9;?]*[A-Za-z]|\s", "", "".join(shown))

    process = subprocess.Popen(
        [sys.executable, "-m", "hivemind_cli_terminal", "--access-key", ACCESS_KEY,
         "--password", PASSWORD, "--host", "ws://127.0.0.1", "--port", str(hive.port)],
        stdin=terminal, stdout=terminal, stderr=terminal,
        env={**os.environ, "TERM": "xterm", "COLUMNS": "200", "LINES": "40",
             "HOME": str(tmp_path), "XDG_CONFIG_HOME": str(tmp_path / "config")})
    os.close(terminal)
    reader = threading.Thread(target=read, daemon=True)
    reader.start()
    try:
        _until(lambda: "Input>" in text(), 60)
        hive.hm_protocol.db.delete_client(ACCESS_KEY)
        _disconnect(hive, 1000, "")
        _until(lambda: "PressEntertostop." in text(), 60)
        os.write(screen, b"\n")
        assert process.wait(15) == 1
        reader.join(5)
        assert "Error:HiveMindrefusedthisclient:invalidapikey" in text()
    finally:
        process.kill()
        process.wait()
        os.close(screen)

import shlex
import socket
import ssl
import sys
from threading import Thread

from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from ovos_bus_client import Message
from ovos_utils.log import LOG

try:
    from curses import wrapper
    import curses
except ImportError:
    print("WARNING: curses interface not available")
    curses = None

LOG.set_level("ERROR")

#: seconds that a server has to answer a TLS handshake
TLS_TIMEOUT = 10


def check_tls(host, port):
    """Raise ConnectionError when the server at a wss:// address has no TLS.

    A server with no TLS waits for the end of an HTTP request and never
    answers, so without this check the connection attempt has no end.
    """
    address = (host.removeprefix("wss://").strip("/[]"), port)
    context = ssl.create_default_context()
    # the client checks the certificate, this only asks for an answer
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    try:
        sock = socket.create_connection(address, timeout=TLS_TIMEOUT)
    except OSError:
        return  # no server yet: the client tries again by itself
    with sock:
        try:
            context.wrap_socket(sock, server_hostname=address[0]).close()
        except OSError as error:
            raise ConnectionError(
                f"no TLS connection to {host}:{port} ({error}). If the server "
                f"has no TLS, use ws:// in place of wss://.") from None


def refusal(reason):
    """One line for a server that refused this client."""
    reason = reason.removeprefix("HiveMind refused this identity: ")
    line = f"HiveMind refused this client: {reason}"
    if "forget-server" in reason:
        return line
    if "too many failed handshakes" in reason:
        return (f"{line}. Check the password, then wait 60 seconds (the "
                f"default of the server) before you try again.")
    return f"{line}. Check the access key and the password."


class JarbasCliTerminal(Thread):
    platform = "JarbasCliTerminalV0.5"

    def __init__(self, access_key=None,
                 host="wss://127.0.0.1",
                 port=5678,
                 password=None,
                 self_signed=False,
                 lang="en-us", bus=None, identity=None,
                 handshake_max_retries=None):
        super().__init__()
        self.lang = lang
        self.shown = set()  # denials and errors, each one is printed once
        self.in_session = True
        self.refused = None  # the reason, when the server refused this client

        if bus:
            # got a connection already
            self.bus = bus
        else:
            if host.startswith("wss://"):
                check_tls(host, port)
            # connect to hivemind
            self.bus = HiveMessageBusClient(access_key, host=host, port=port, password=password,
                                            self_signed=self_signed,
                                            identity=identity or NodeIdentity(app_name="hivemind-cli"))

            self.bus.emitter.on("error", self.handle_error)
            try:
                self._connect(host, port, handshake_max_retries)
            except BaseException as error:
                # or its thread continues to connect to this server
                self.bus.close()
                if isinstance(error, ConnectionRefusedError):
                    raise ConnectionError(refusal(str(error))) from None
                raise

        self.bus.on_mycroft("speak", self.handle_speak)
        self.bus.on_mycroft("hive.policy.denied", self.handle_denied)
        self.bus.emitter.on("close", self.handle_close)
        self.bus.emitter.on("auth_rejected", self.handle_refused)

    def _connect(self, host, port, max_retries):
        """Connect. Without max_retries, wait for a server that is down."""
        try:
            # only a bounded wait reports a wrong password
            self.bus.connect(handshake_max_retries=1 if max_retries is None else max_retries)
            return
        except RuntimeError:
            if max_retries is not None:
                raise
        self.notice(f"no connection to {host}:{port} yet, the client continues "
                    f"to try. Press Ctrl+C to stop.")
        while True:
            try:
                self.bus.wait_for_handshake(max_retries=1)
                return
            except RuntimeError:
                continue

    # terminal
    def say(self, utterance):
        self.bus.emit(Message("recognizer_loop:utterance",
                              {"utterances": [utterance],
                               "lang": self.lang},
                              {"destination": "hive"}))

    def ask(self, utterance):
        """Send a typed line, or tell the user that it was not sent."""
        try:
            self.say(utterance)
            self.in_session = True
        except (RuntimeError, ValueError):
            if self.refused:
                raise ConnectionError(refusal(self.refused)) from None
            self.notice("not sent: there is no connection to HiveMind. Ask "
                        "again when the client has connected again by itself.")

    def speak(self, utterance):
        print(" Mycroft:", utterance)

    def notice(self, text):
        """Show a line about the connection, and keep it out of a pipe."""
        print(text, file=sys.stderr)

    def notice_once(self, text):
        if text not in self.shown:
            self.shown.add(text)
            self.notice(text)

    def run(self):
        """Send each typed line, until the end of the input.

        Raises:
            ConnectionError: the server refused this client.
        """
        print("ask mycroft:")
        while True:
            try:
                utterance = input()
            except EOFError:
                return
            self.ask(utterance)

    def handle_denied(self, message):
        denied, code = message.data["denied_type"], message.data["code"]
        if code == "acl_disallowed_type":
            fix = ("to allow it, run this on the server: hivemind-core "
                   f"allow-msg {shlex.quote(denied)} <client id>")
        else:
            fix = message.data["reason"] or code
        # repr() keeps control characters of the server away from the terminal
        self.notice_once(f"HiveMind denied {denied!r}: {fix}")

    def handle_error(self, error):
        self.notice_once(f"connection error: {error}")

    def handle_close(self):
        if self.in_session and not self.bus.stopping:
            self.in_session = False
            self.notice("connection to HiveMind lost, the client connects again by itself")

    def handle_refused(self, reason):
        self.refused = reason
        self.notice(f"{refusal(reason)} Press Enter to stop.")

    def handle_speak(self, message):
        utterance = message.data["utterance"]
        self.speak(utterance)


if curses is None:
    JarbasCursesTerminal = JarbasCliTerminal
else:

    class JarbasCursesTerminal(JarbasCliTerminal):
        platform = "JarbasCursesTerminalV0.5"
        msg_box = None  # until the interface starts

        # terminal
        def speak(self, utterance):
            self.msg_box.addstr(f"Mycroft > {utterance} \n")
            self._refresh()

        def notice(self, text):
            if self.msg_box is None:
                super().notice(text)
                return
            self.msg_box.addstr(f"{text}\n")
            self._refresh()

        def _refresh(self):
            self.header_box.refresh()
            self.msg_box.refresh()
            self.input_box.refresh()

        def _run_curses_gui(self, stdscr):
            curses.echo()
            lasty, lastx = stdscr.getmaxyx()
            self.input_box = curses.newwin(0, lastx, lasty - 3, 0)

            self.header_box = curses.newwin(lasty - 4, lastx, 0, 0)
            self.header_box.addstr(f"=== {self.platform} ===")

            self.msg_box = curses.newwin(lasty - 4, lastx, 1, 0)
            self.msg_box.scrollok(True)

            while True:
                self._refresh()
                self.input_box.addstr("Input > ")
                msg = self.input_box.getstr()
                self._refresh()
                if msg:
                    utterance = str(msg.decode("utf-8"))
                    self.msg_box.addstr("You > " + utterance + "\n")
                    self.ask(utterance)
                self.input_box.clear()

        def run(self):
            wrapper(self._run_curses_gui)

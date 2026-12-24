import shlex
import socket
import ssl
import sys
import uuid
from threading import Event, Thread

from hivemind_bus_client.client import HiveMessageBusClient
from hivemind_bus_client.identity import NodeIdentity
from ovos_bus_client import Message
from ovos_utils.log import LOG
from websocket import ABNF, WebSocketException

try:
    from curses import wrapper
    import curses
except ImportError:
    print("WARNING: curses interface not available")
    curses = None

LOG.set_level("ERROR")

#: seconds that a server has to answer a TLS handshake
TLS_TIMEOUT = 10

#: seconds that a server has to answer a ping
PING_TIMEOUT = 10

#: seconds for a close that comes after the answers to the pings
CLOSE_TIME = 0.5

#: a close with this reason: another identity used the access key first
CLIENT_KEY_REFUSED = "contradicts the pinned key"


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


class Client(HiveMessageBusClient):
    """A client that knows why a connection ended.

    It stops when the server refuses it a second time and took nothing from it
    in between. The reason can change from one refusal to the next: a server
    can replace it with "invalid message", and the KKpsk0 and XXpsk2
    handshakes fail with different reasons.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # of the last connection
        self.close_code = None
        self.close_reason = ""
        self.refused = False
        # of the closes with 1008, until the server answers
        self._refusals = 0
        self._refusal_reasons = []
        self._pong = None
        self._answer = Event()
        self._closed = Event()

    def on_open(self, *args):
        self._closed.clear()
        super().on_open(*args)

    def create_client(self):
        client = super().create_client()
        client.on_pong = self._on_pong
        return client

    def _on_pong(self, _, data):
        if data == self._pong:
            self._answer.set()

    def on_close(self, *args):
        code, reason = args[1:3] if len(args) > 2 else (None, None)
        self.close_code = code
        self.close_reason = reason or ""
        if code == self.AUTH_REJECTED_CLOSE_CODE:
            self._refusals += 1
            if reason and reason not in self._refusal_reasons:
                self._refusal_reasons.append(reason)
            self.refused = (self._refusals > 1
                            or CLIENT_KEY_REFUSED in self.close_reason)
        super().on_close(*args)
        if code == self.AUTH_REJECTED_CLOSE_CODE and self._refusal_reasons:
            reasons = "; ".join(self._refusal_reasons)
            if self._auth_rejected:  # the library keeps the last reason only
                self._auth_rejected = reasons
            elif self.refused:
                self.latch_refusal(reasons)
        elif self.refused and not self._auth_rejected:
            self.latch_refusal("the server gave no reason")
        self._closed.set()
        self._answer.set()

    def server_answers(self):
        """True when the server took all that this client sent until now.

        The client reports a session before the server checks its Noise key,
        and the server sends nothing when it accepts the key.

        hivemind-websocket-protocol reads one frame after the other, so the
        close of a refused client can come after the answer to one ping, but
        not after the answer to a second one. Another server can answer pings
        while it reads a message, so CLOSE_TIME comes on top.
        """
        for _ in range(2):
            self._answer.clear()
            self._pong = uuid.uuid4().bytes
            try:
                self.client.send(self._pong, ABNF.OPCODE_PING)
            except (WebSocketException, OSError):
                self._closed.wait(1)  # for the reason
                return False
            if not self._answer.wait(PING_TIMEOUT) or self._closed.is_set():
                return False
        if self._closed.wait(CLOSE_TIME):
            return False
        self._refusals = 0
        self._refusal_reasons = []
        return True


def lost(reason):
    """One line for a connection that ended."""
    if reason:
        # repr() keeps control characters of the server away from the terminal
        return (f"HiveMind closed the connection: {reason!r}. The client tries "
                f"to connect again.")
    return "connection to HiveMind lost, the client tries to connect again."


def refusal(reason):
    """One line for a server that refused this client."""
    reason = reason.removeprefix("HiveMind refused this identity: ")
    line = f"HiveMind refused this client: {reason}"
    if "forget-server" in reason:
        return line
    if CLIENT_KEY_REFUSED in reason:
        line += (". The server accepts only the identity that used this "
                 "access key first. ")
    else:
        line += ". Check the access key and the password."
        if "invalid api key" in reason or "the password is wrong" in reason:
            return line
        line += (" If another application uses this access key, the server "
                 "accepts only that application. ")
    line += ("Use a new access key for this application, or run "
             "'hivemind-core reset-noise-pin <client id>' on the server.")
    if "too many failed handshakes" in reason:
        line += (" Then wait 60 seconds (the default of the server) before "
                 "you try again.")
    return line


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
        self.lost = Event()
        self.shown_loss = None  # the last line about a lost connection
        self.refused = None  # the reason, when the server refused this client

        if bus:
            # got a connection already
            self.bus = bus
        else:
            if host.startswith("wss://"):
                check_tls(host, port)
            # connect to hivemind
            self.bus = Client(access_key, host=host, port=port, password=password,
                              self_signed=self_signed,
                              identity=identity or NodeIdentity(app_name="hivemind-cli"))

            self.bus.emitter.on("error", self.handle_error)
            self.bus.emitter.on("close", self.handle_early_close)
            try:
                self._connect(host, port, handshake_max_retries)
            except BaseException as error:
                # or its thread continues to connect to this server
                self.bus.close()
                if isinstance(error, ConnectionRefusedError):
                    raise ConnectionError(refusal(str(error))) from None
                raise
            self.bus.emitter.remove_listener("close", self.handle_early_close)

        self.bus.on_mycroft("speak", self.handle_speak)
        self.bus.on_mycroft("hive.policy.denied", self.handle_denied)
        self.bus.emitter.on("close", self.handle_close)
        self.bus.emitter.on("auth_rejected", self.handle_refused)
        Thread(target=self._tell_reconnects, daemon=True).start()

    def _connect(self, host, port, max_retries):
        """Connect. Without max_retries, wait for a server that is down."""
        try:
            # only a bounded wait reports a wrong password
            self.bus.connect(handshake_max_retries=1 if max_retries is None else max_retries)
            if self.bus.server_answers():
                return
            if max_retries is not None and not self.bus.refused:
                raise ConnectionError(lost(self.bus.close_reason))
        except RuntimeError:
            if max_retries is not None:
                raise
            self.notice(f"no connection to {host}:{port} yet, the client "
                        f"continues to try. Press Ctrl+C to stop.")
        while True:
            try:
                self.bus.wait_for_handshake(max_retries=1)
            except RuntimeError:
                continue
            if self.bus.server_answers():
                return

    def _tell_reconnects(self):
        while not self.bus.stopping:
            if (self.lost.wait(1) and self.bus.handshake_event.wait(1)
                    and (not isinstance(self.bus, Client)
                         or self.bus.server_answers())):
                self.lost.clear()
                self.shown_loss = None
                self.notice("connected to HiveMind again")

    # terminal
    def say(self, utterance):
        self.bus.emit(Message("recognizer_loop:utterance",
                              {"utterances": [utterance],
                               "lang": self.lang},
                              {"destination": "hive"}))

    def ask(self, utterance):
        """Send a typed line, or tell the user that it was not sent.

        Raises:
            ConnectionError: the server refused this client.
        """
        if self.refused:
            raise ConnectionError(refusal(self.refused))
        try:
            self.say(utterance)
        except (RuntimeError, ValueError):
            self.notice("not sent: there is no connection to HiveMind. Ask "
                        "again after the line 'connected to HiveMind again'.")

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

    def handle_early_close(self):
        # 1008 ends an attempt with a wrong password too, and the client stops
        # at the second one
        if (self.bus.close_reason
                and self.bus.close_code != self.bus.AUTH_REJECTED_CLOSE_CODE):
            self.notice_once(lost(self.bus.close_reason))

    def handle_close(self):
        # a bus from the caller does not keep the reason
        own = isinstance(self.bus, Client)
        line = lost(self.bus.close_reason if own else "")
        if (line != self.shown_loss and not self.bus.stopping
                and not (self.refused or own and self.bus.refused)):
            self.shown_loss = line
            self.notice(line)
        self.lost.set()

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
                if msg or self.refused:
                    utterance = str(msg.decode("utf-8"))
                    self.msg_box.addstr("You > " + utterance + "\n")
                    self.ask(utterance)
                self.input_box.clear()

        def run(self):
            wrapper(self._run_curses_gui)

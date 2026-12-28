"""Computer side of the Pierre firmware's messages (firmware 0.3.0 and later).

    from pierre_link import PierreLink

    with PierreLink("COM3") as piano:      # waits until the Uno says it is ready
        piano.note_on(0, 100)              # channel 0, loudness 1 to 127
        time.sleep(0.3)
        piano.note_off(0)
                                           # leaving the block releases every key

Channel = board * 16 + coil - 1, the same as before. Needs pyserial.

Try one key from a terminal:   python pierre_link.py COM3 0
"""
import sys
import threading
import time

CMD_NOTE, CMD_ALIVE, CMD_STOP, CMD_HELLO = 0x90, 0xA0, 0xB0, 0xC0
BAUD = 115200
ALIVE_EVERY = 0.1      # seconds; the Uno releases every key after 0.5 s of silence
READY_TIMEOUT = 8.0
QUIET_START = 2.5      # opening the port restarts the Uno. Say nothing meanwhile: its
                       # bootloader would take our bytes for a firmware upload
ASK_EVERY = 1.0        # after that, ask it to identify itself this often


def crc7(data):
    """Check value sent as the last byte of each message."""
    crc = 0x5A
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = ((crc << 1) ^ 0x12) & 0xFF if crc & 0x80 else (crc << 1) & 0xFF
    return crc >> 1


def message(command, a=0, b=0):
    body = bytes((command, a, b))
    return body + bytes((crc7(body),))


class PierreLink:
    def __init__(self, port, on_report=None, _serial=None):
        """port: "COM3", "/dev/ttyACM0" and so on.
        on_report: called with each report line from the Uno; default prints it.
        """
        if _serial is None:
            import serial
            _serial = serial.Serial(port, BAUD, timeout=0.05, write_timeout=1)
        self._serial = _serial
        self._on_report = on_report or (lambda text: print("Uno:", text, file=sys.stderr))
        self._lock = threading.RLock()
        self._held = set()
        self._closing = threading.Event()
        self._ready = threading.Event()
        self._last_sent = 0.0
        self.error = None          # set if the USB connection fails
        self.info = {}             # what the Uno said about itself: fw, board, boards...
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        if not self._ready.wait(READY_TIMEOUT):
            self._shut()
            raise TimeoutError("The Uno did not say it was ready. Check the port, and "
                               "that firmware 0.3.0 or later is on it.") from self.error

    # ---- playing ----
    def note_on(self, channel, loudness=127):
        loudness = max(1, min(127, int(loudness)))
        self._check(channel)
        with self._lock:
            self._held.add(channel)
            self._send(message(CMD_NOTE, channel, loudness))

    def note_off(self, channel):
        self._check(channel)
        with self._lock:
            self._held.discard(channel)
            self._send(message(CMD_NOTE, channel, 0))

    def send(self, channel, state):
        """Stand-in for the old two-byte message [channel, 0 or 1]."""
        if state:
            self.note_on(channel)
        else:
            self.note_off(channel)

    def stop_all(self):
        with self._lock:
            self._held.clear()
            self._send(message(CMD_STOP))

    def close(self):
        if self._closing.is_set():
            return
        try:
            self.stop_all()
            self._serial.flush()
        except Exception:
            pass                   # port already gone: the Uno releases the keys itself
        self._shut()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    # ---- inside ----
    def _channels(self):
        return int(self.info.get("boards", 7)) * 16

    def _check(self, channel):
        if self.error:
            raise ConnectionError("Lost the connection to the Uno") from self.error
        if not 0 <= channel < self._channels():
            raise ValueError(f"channel {channel} is outside 0 to {self._channels() - 1}")

    def _send(self, data):
        with self._lock:
            self._serial.write(data)
            self._last_sent = time.monotonic()

    def _shut(self):
        self._closing.set()
        if threading.current_thread() is not self._thread:
            self._thread.join(2)
        self._serial.close()

    def _run(self):
        """Keep telling the Uno we are here, and read its reports."""
        text = b""
        ask_at = time.monotonic() + QUIET_START
        try:
            while not self._closing.is_set():
                now = time.monotonic()
                if self._ready.is_set():
                    if now - self._last_sent >= ALIVE_EVERY:
                        self._send(message(CMD_ALIVE))
                elif now >= ask_at:
                    # An Uno that did not restart only says READY when asked.
                    ask_at = now + ASK_EVERY
                    self._send(message(CMD_HELLO))
                text += self._serial.read(max(1, self._serial.in_waiting))
                *lines, text = text.split(b"\n")
                for line in lines:
                    self._report(line.decode("ascii", "replace").strip())
        except Exception as problem:
            self.error = problem

    def _report(self, line):
        if line.startswith("READY "):
            if self._ready.is_set():
                self._on_report("restarted: " + line)
                return
            self.info = dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)
            self._ready.set()
        elif self._ready.is_set() and line:
            if line.startswith("BAD "):
                # The damaged message may have been a release. Release every key
                # that should be up, so none is left down.
                with self._lock:
                    self._send(b"".join(message(CMD_NOTE, ch, 0)
                                        for ch in range(self._channels()) if ch not in self._held))
            self._on_report(line)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: python pierre_link.py PORT CHANNEL")
    with PierreLink(sys.argv[1]) as piano:
        print("Uno is ready:", piano.info)
        piano.note_on(int(sys.argv[2]), 100)
        time.sleep(0.3)
        piano.note_off(int(sys.argv[2]))
        time.sleep(0.1)

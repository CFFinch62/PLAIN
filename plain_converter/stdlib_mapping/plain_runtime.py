"""
Python versions of PLAIN built-ins that have no one-line Python equivalent.

The PLAIN -> Python converter copies the functions a program needs from this
file into the top of the converted program, so the result is a single .py
file with nothing extra to install. (The serial port functions are the one
exception: they need the third-party "pyserial" package.)

Each function mirrors the matching built-in in internal/runtime/*.go. Keep
them in step when a built-in changes.

Rules for this file, so the converter can copy pieces of it:
- only plain top-level imports, assignments, functions and classes
- every name defined here starts with "plain_" or "_plain_" or "Plain"
"""

import dataclasses
import datetime
import decimal
import inspect
import os
import shutil
import socket
import sys
import threading
import time


# ---------------------------------------------------------------------------
# Text formatting
# ---------------------------------------------------------------------------

_plain_float_precision = [-1]


def plain_set_float_precision(places):
    """set_float_precision(n): fixed decimal places for floats; -1 resets."""
    _plain_float_precision[0] = int(places)


def plain_str(value):
    """Text form of a value, written the way PLAIN's display() writes it."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, float):
        places = _plain_float_precision[0]
        if places >= 0:
            return f"{value:.{places}f}"
        if value != value:
            return "NaN"
        if value in (float("inf"), float("-inf")):
            return "+Inf" if value > 0 else "-Inf"
        sign, all_digits, exponent = decimal.Decimal(repr(value)).as_tuple()
        point = len(all_digits) + exponent      # digits before the decimal point
        digits = "".join(str(d) for d in all_digits).rstrip("0") or "0"
        if digits == "0":
            return "-0" if sign else "0"
        lead = "-" if sign else ""
        power = point - 1
        if power < -4 or power >= 6:
            mantissa = digits[0] + ("." + digits[1:] if len(digits) > 1 else "")
            return f"{lead}{mantissa}e{'+' if power >= 0 else '-'}{abs(power):02d}"
        if point <= 0:
            return f"{lead}0.{'0' * -point}{digits}"
        if point >= len(digits):
            return f"{lead}{digits}{'0' * (point - len(digits))}"
        return f"{lead}{digits[:point]}.{digits[point:]}"
    if isinstance(value, list):
        return "[" + ", ".join(plain_str(item) for item in value) + "]"
    if isinstance(value, dict):
        pairs = (f'"{key}": {plain_str(item)}' for key, item in value.items())
        return "{" + ", ".join(pairs) + "}"
    if isinstance(value, (bytes, bytearray)):
        return f"<bytes len={len(value)}>"
    return str(value)


def plain_display(*values):
    """display(a, b, ...) with PLAIN's formatting of each value."""
    print(" ".join(plain_str(value) for value in values))


def _plain_digits(value, name, base, width):
    """Shared by to_hex() and to_bin()."""
    if isinstance(value, bool):
        return "1" if value else "0"
    if isinstance(value, int):
        digits = format(abs(value), "X" if base == 16 else "b")
        return "-" + digits if value < 0 else digits
    if isinstance(value, str):
        # One group per character, placed as PLAIN places them: a character
        # that takes several bytes leaves empty groups after it.
        parts = []
        for char in value:
            parts.append(format(ord(char), f"0{width}{'X' if base == 16 else 'b'}"))
            parts.extend([""] * (len(char.encode("utf-8")) - 1))
        return " ".join(parts)
    raise Exception(f"{name}() argument must be an integer, boolean, or string")


def plain_to_hex(value):
    """to_hex(value): 255 -> "FF", "Hi" -> "48 69"."""
    return _plain_digits(value, "to_hex", 16, 2)


def plain_to_bin(value):
    """to_bin(value): 5 -> "101", "Hi" -> "01001000 01101001"."""
    return _plain_digits(value, "to_bin", 2, 8)


def _plain_from_codes(text, name, base, kind):
    """Shared by from_hex() and from_bin()."""
    if not isinstance(text, str):
        raise Exception(f"{name}() argument must be a string")
    chars = []
    for part in text.split():
        try:
            chars.append(chr(int(part, base)))
        except (ValueError, OverflowError):
            raise Exception(
                f'{name}() cannot read "{part}" as a {kind} character code') from None
    return "".join(chars)


def plain_from_hex(text):
    """from_hex(text): "48 69" -> "Hi"."""
    return _plain_from_codes(text, "from_hex", 16, "hex")


def plain_from_bin(text):
    """from_bin(text): "01001000 01101001" -> "Hi"."""
    return _plain_from_codes(text, "from_bin", 2, "binary")


def plain_remove(collection, item):
    """remove(list, value) or remove(table, key)."""
    if isinstance(collection, dict):
        if item not in collection:
            raise Exception("remove() key not found in table")
        del collection[item]
    elif item in collection:
        collection.remove(item)
    else:
        raise Exception("remove() item not found in list")


def plain_type_of(value):
    """type_of(value): PLAIN's name for the value's type."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "float"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "list"
    if isinstance(value, dict):
        return "table"
    if isinstance(value, (bytes, bytearray)):
        return "bytes"
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return "record"
    if callable(value):
        return "task"
    return getattr(value, "plain_type", type(value).__name__)


def plain_date():
    """date(): the current date and time as a table."""
    now = datetime.datetime.now()
    return {"year": now.year, "month": now.month, "day": now.day,
            "hour": now.hour, "minute": now.minute, "second": now.second}


def plain_split_path(path):
    """split_path(path): [directory, filename]."""
    directory, filename = os.path.split(path)
    if directory != os.sep:
        directory = directory.rstrip(os.sep)
    else:
        directory = ""
    return [directory, filename]


# ---------------------------------------------------------------------------
# File handles
# ---------------------------------------------------------------------------

def plain_open(path, mode):
    """open(path, mode): mode is r, w, a, rb, wb or ab."""
    if path in ("/dev/stdout", "/dev/stderr"):
        if mode not in ("w", "a"):
            raise Exception(f"open() {path} can only be opened in write "
                            f"('w') or append ('a') mode")
        return sys.stdout if path == "/dev/stdout" else sys.stderr
    if mode not in ("r", "w", "a", "rb", "wb", "ab"):
        raise Exception(f"open() invalid mode '{mode}' (use r, w, a, rb, wb, ab)")
    try:
        if "b" in mode:
            return open(path, mode)
        return open(path, mode, encoding="utf-8", newline="")
    except OSError as error:
        raise Exception(f"open() failed: {error}") from None


def plain_close(handle):
    """close(handle)"""
    if handle in (sys.stdout, sys.stderr):
        handle.flush()
        return
    if handle.closed:
        raise Exception("close() file already closed")
    handle.close()


def plain_read(handle):
    """read(handle): everything that is left in the file."""
    return handle.read()


def plain_read_line(handle):
    """read_line(handle): the next line without its newline, or null at the end."""
    line = handle.readline()
    if not line:
        return None
    newline = b"\n" if isinstance(line, bytes) else "\n"
    return line[:-1] if line.endswith(newline) else line


def plain_read_bytes(handle, count):
    """read_bytes(handle, count)"""
    return handle.read(count)


def plain_write(handle, content):
    """write(handle, content)"""
    if not isinstance(content, (str, bytes, bytearray)):
        raise Exception("write() second argument must be string or bytes")
    handle.write(content)
    handle.flush()


def plain_write_line(handle, text):
    """write_line(handle, text)"""
    handle.write(text + "\n")
    handle.flush()


# ---------------------------------------------------------------------------
# Console: positioning, colour, drawing
# ---------------------------------------------------------------------------

def _plain_out(text):
    sys.stdout.write(text)
    sys.stdout.flush()


_plain_colors = {"black": 0, "red": 1, "green": 2, "yellow": 3, "blue": 4,
                 "magenta": 5, "cyan": 6, "white": 7, "default": 9}


def plain_clear():
    """clear(): clear the screen and move the cursor to the top left."""
    _plain_out("\033[2J\033[H")


def plain_text_at(x, y, text):
    """text_at(x, y, text): print text at column x, row y (both start at 1)."""
    _plain_out(f"\033[{y};{x}H{plain_str(text)}")


def plain_text_color(foreground, background=None):
    """text_color(foreground [, background])"""
    for offset, name in ((30, foreground), (40, background)):
        if name is None:
            continue
        if name.lower() not in _plain_colors:
            raise Exception(
                f"text_color() invalid color: {name} (use black, red, green, "
                f"yellow, blue, magenta, cyan, white, default)")
        _plain_out(f"\033[{offset + _plain_colors[name.lower()]}m")


def plain_draw_line(x, y, length, direction, char=None):
    """draw_line(x, y, length, direction [, char])"""
    direction = direction.lower()
    if direction not in ("h", "v", "horizontal", "vertical"):
        raise Exception("draw_line() direction must be 'h', 'v', "
                        "'horizontal', or 'vertical'")
    horizontal = direction in ("h", "horizontal")
    mark = char[0] if char else ("-" if horizontal else "|")
    if horizontal:
        _plain_out(f"\033[{y};{x}H" + mark * length)
    else:
        for i in range(length):
            _plain_out(f"\033[{y + i};{x}H{mark}")


def plain_draw_box(x, y, width, height, title=""):
    """draw_box(x, y, width, height [, title])"""
    title = plain_str(title)
    inner = "─" * max(width - 2, 0)
    _plain_out(f"\033[{y};{x}H┌{inner}┐")
    title_width = len(title.encode("utf-8"))
    if title and width > title_width + 4:
        _plain_out(f"\033[{y};{x + (width - title_width) // 2}H {title} ")
    for i in range(1, height - 1):
        _plain_out(f"\033[{y + i};{x}H│")
        _plain_out(f"\033[{y + i};{x + width - 1}H│")
    _plain_out(f"\033[{y + height - 1};{x}H└{inner}┘")


def plain_screen_size():
    """screen_size(): [columns, rows]"""
    size = shutil.get_terminal_size(fallback=(80, 24))
    return [size.columns, size.lines]


def plain_screen_alt():
    _plain_out("\033[?1049h")


def plain_screen_main():
    _plain_out("\033[?1049l")


def plain_cursor_show():
    _plain_out("\033[?25h")


def plain_cursor_hide():
    _plain_out("\033[?25l")


def plain_cursor_pos(x, y):
    _plain_out(f"\033[{y};{x}H")


def plain_mouse_enable():
    _plain_out("\033[?1000h\033[?1006h")


def plain_mouse_disable():
    _plain_out("\033[?1006l\033[?1000l")


def plain_text_reset():
    _plain_out("\033[0m")


def plain_text_bold():
    _plain_out("\033[1m")


def plain_text_dim():
    _plain_out("\033[2m")


def plain_text_italic():
    _plain_out("\033[3m")


def plain_text_underline():
    _plain_out("\033[4m")


def plain_text_blink():
    _plain_out("\033[5m")


def plain_text_reverse():
    _plain_out("\033[7m")


def plain_text_strike():
    _plain_out("\033[9m")


def plain_text_color_256(foreground, background=None):
    """text_color_256(fg [, bg])"""
    _plain_out(f"\033[38;5;{foreground}m")
    if background is not None:
        _plain_out(f"\033[48;5;{background}m")


def plain_text_color_rgb(r, g, b, back_r=None, back_g=None, back_b=None):
    """text_color_rgb(r, g, b [, br, bg, bb])"""
    _plain_out(f"\033[38;2;{r};{g};{b}m")
    if back_r is not None:
        _plain_out(f"\033[48;2;{back_r};{back_g};{back_b}m")


# ---------------------------------------------------------------------------
# Console: raw mode, keyboard and mouse
# ---------------------------------------------------------------------------

_plain_raw_state = [None]


def plain_set_raw_mode():
    """set_raw_mode(): deliver each key at once, without echo."""
    if os.name == "nt":
        return  # Windows reads single keys without a mode switch
    import termios
    import tty
    descriptor = sys.stdin.fileno()
    try:
        _plain_raw_state[0] = termios.tcgetattr(descriptor)
        tty.setraw(descriptor)
    except termios.error as error:
        raise Exception(f"set_raw_mode() failed: {error}") from None


def plain_set_cooked_mode():
    """set_cooked_mode(): undo set_raw_mode()."""
    if _plain_raw_state[0] is None:
        return
    import termios
    termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, _plain_raw_state[0])
    _plain_raw_state[0] = None


_plain_csi_keys = {"A": "UP", "B": "DOWN", "C": "RIGHT", "D": "LEFT",
                   "H": "HOME", "F": "END", "Z": "SHIFT_TAB",
                   "P": "F1", "Q": "F2", "R": "F3", "S": "F4"}
_plain_tilde_keys = {"2": "INS", "3": "DEL", "5": "PGUP", "6": "PGDN",
                     "15": "F5", "17": "F6", "18": "F7", "19": "F8",
                     "20": "F9", "21": "F10", "23": "F11", "24": "F12"}
_plain_windows_keys = {"H": "UP", "P": "DOWN", "M": "RIGHT", "K": "LEFT",
                       "G": "HOME", "O": "END", "I": "PGUP", "Q": "PGDN",
                       "R": "INS", "S": "DEL", ";": "F1", "<": "F2",
                       "=": "F3", ">": "F4", "?": "F5", "@": "F6", "A": "F7",
                       "B": "F8", "C": "F9", "D": "F10"}
_plain_mouse_buttons = {0: "left", 1: "middle", 2: "right", 3: "none"}


def _plain_key_name(code):
    """Name of a single key byte."""
    if code in (0x0D, 0x0A):
        return "ENTER"
    if code == 0x09:
        return "TAB"
    if code in (0x7F, 0x08):
        return "BACKSPACE"
    if code == 0x20:
        return "SPACE"
    if code == 0x1B:
        return "ESCAPE"
    if code < 0x20:
        return "CTRL_" + chr(code + 64)
    return chr(code)


def _plain_decode_input(data):
    """Turn raw terminal bytes into (key name, mouse event or None)."""
    if not data:
        return "", None
    if len(data) >= 6 and data[:3] == b"\x1b[<":
        text = data[3:].decode("ascii", "replace")
        numbers = (text[:-1].split(";") + ["0", "0", "0"])[:3]
        try:
            code, x, y = (int(n) for n in numbers)
        except ValueError:
            code, x, y = 0, 0, 0
        action = "press"
        if text.endswith("m"):
            action = "release"
        elif code & 32:
            action = "move"
        return "", {"type": "mouse", "action": action,
                    "button": _plain_mouse_buttons[code & 3], "x": x, "y": y}
    if len(data) >= 6 and data[:3] == b"\x1b[M":
        code, x, y = data[3] - 32, data[4] - 32, data[5] - 32
        released = code & 3 == 3
        return "", {"type": "mouse",
                    "action": "release" if released else "press",
                    "button": "none" if released else _plain_mouse_buttons[code & 3],
                    "x": x, "y": y}
    if len(data) == 1:
        return _plain_key_name(data[0]), None
    if data[0] == 0x1B:
        rest = data[2:].decode("ascii", "replace")
        if data[1:2] == b"[":
            if not rest:
                return "ESCAPE", None
            if rest[0] in _plain_csi_keys:
                return _plain_csi_keys[rest[0]], None
            if len(rest) >= 2 and rest.endswith("~") and rest[:-1] in _plain_tilde_keys:
                return _plain_tilde_keys[rest[:-1]], None
            return "ESC[" + rest, None
        if data[1:2] == b"O":
            if not rest:
                return "ESCAPE", None
            if rest[0] in "PQRSHF":
                return _plain_csi_keys[rest[0]], None
            return "ESCO" + rest, None
        return "ESCAPE", None
    return data.decode("utf-8", "replace"), None


def _plain_read_input():
    """Wait for one key press or mouse event."""
    if os.name == "nt":
        import msvcrt
        char = msvcrt.getwch()
        if char in ("\x00", "\xe0"):
            return _plain_windows_keys.get(msvcrt.getwch(), "ESCAPE"), None
        if ord(char) < 128:
            return _plain_key_name(ord(char)), None
        return char, None
    sys.stdout.flush()
    return _plain_decode_input(os.read(sys.stdin.fileno(), 32))


def plain_get_key():
    """get_key(): wait for a key and return its name. Needs set_raw_mode()."""
    while True:
        key, mouse = _plain_read_input()
        if mouse is None:
            return key


def plain_get_event():
    """get_event(): wait for a key or mouse event and return it as a table."""
    key, mouse = _plain_read_input()
    if mouse is not None:
        return mouse
    return {"type": "key", "key": key}


# ---------------------------------------------------------------------------
# Timers and events
# ---------------------------------------------------------------------------

class PlainTimer:
    """A timer made by create_timer() or create_timeout()."""
    plain_type = "timer"
    next_id = 1

    def __init__(self, interval, callback, one_shot):
        self.id = PlainTimer.next_id
        PlainTimer.next_id += 1
        self.interval = interval
        self.callback = callback
        self.one_shot = one_shot
        self.running = False
        self.cancelled = False
        self.stop = threading.Event()

    def __str__(self):
        return f"<timer id={self.id}>"

    def __bool__(self):
        return not self.cancelled


class _PlainEvents:
    lock = threading.RLock()
    timers = {}
    threads = []
    running = False
    stop = None


def _plain_new_timer(interval, callback, one_shot, name):
    if isinstance(interval, bool) or not isinstance(interval, int):
        raise Exception(f"{name}() first argument must be an integer (milliseconds)")
    if not callable(callback):
        raise Exception(f"{name}() second argument must be a task")
    timer = PlainTimer(interval, callback, one_shot)
    with _PlainEvents.lock:
        _PlainEvents.timers[timer.id] = timer
    return timer


def plain_create_timer(interval, callback):
    """create_timer(interval, callback): repeats until stopped."""
    return _plain_new_timer(interval, callback, False, "create_timer")


def plain_create_timeout(delay, callback):
    """create_timeout(delay, callback): fires once."""
    return _plain_new_timer(delay, callback, True, "create_timeout")


def _plain_run_timer(timer, stop):
    started = time.monotonic()
    due = started
    while True:
        due += timer.interval / 1000
        if stop.wait(max(0.0, due - time.monotonic())):
            return
        with _PlainEvents.lock:
            if timer.cancelled or not timer.running:
                return
        elapsed = int((time.monotonic() - started) * 1000)
        try:
            if len(inspect.signature(timer.callback).parameters) >= 2:
                timer.callback(timer, elapsed)
            else:
                timer.callback()
        except Exception as error:
            print(f"Timer error in {timer.callback.__name__}: {error}")
            plain_cancel_timer(timer)
        if timer.one_shot:
            plain_cancel_timer(timer)
            return


def plain_start_timer(timer):
    """start_timer(timer)"""
    with _PlainEvents.lock:
        if timer.running or timer.cancelled:
            return
        timer.running = True
        thread = threading.Thread(target=_plain_run_timer,
                                  args=(timer, timer.stop), daemon=True)
        _PlainEvents.threads.append(thread)
    thread.start()


def plain_stop_timer(timer):
    """stop_timer(timer): pause it; start_timer() runs it again."""
    with _PlainEvents.lock:
        if not timer.running:
            return
        timer.running = False
        timer.stop.set()
        timer.stop = threading.Event()


def plain_cancel_timer(timer):
    """cancel_timer(timer): stop it for good."""
    with _PlainEvents.lock:
        if timer.running:
            timer.running = False
            timer.stop.set()
        timer.cancelled = True
        _PlainEvents.timers.pop(timer.id, None)


def plain_wait_for_events():
    """wait_for_events(): return when every started timer has finished."""
    with _PlainEvents.lock:
        _PlainEvents.running = True
        _PlainEvents.stop = threading.Event()
    while True:
        with _PlainEvents.lock:
            alive = [t for t in _PlainEvents.threads
                     if t.is_alive() and t is not threading.current_thread()]
            _PlainEvents.threads[:] = alive
        if not alive:
            break
        alive[0].join(0.05)
    with _PlainEvents.lock:
        _PlainEvents.running = False


def plain_run_events(duration):
    """run_events(milliseconds): let timers run for that long."""
    with _PlainEvents.lock:
        _PlainEvents.running = True
        _PlainEvents.stop = stop = threading.Event()
    stop.wait(duration / 1000)
    with _PlainEvents.lock:
        _PlainEvents.running = False


def plain_stop_events():
    """stop_events(): end wait_for_events()/run_events() and stop all timers."""
    with _PlainEvents.lock:
        if _PlainEvents.running and _PlainEvents.stop is not None:
            _PlainEvents.stop.set()
            _PlainEvents.running = False
        for timer in list(_PlainEvents.timers.values()):
            if timer.running:
                timer.running = False
                timer.stop.set()


# ---------------------------------------------------------------------------
# Serial ports (needs: pip install pyserial)
# ---------------------------------------------------------------------------

def _plain_serial_module():
    try:
        import serial
        import serial.tools.list_ports
    except ImportError:
        raise Exception("The serial port functions need the 'pyserial' "
                        "package. Install it with: pip install pyserial") from None
    return serial


def _plain_open_port(port, name):
    if not port.is_open:
        raise Exception(f"{name}() port is closed")
    return port


def plain_serial_ports():
    """serial_ports(): names of the serial ports on this computer."""
    serial = _plain_serial_module()
    return [port.device for port in serial.tools.list_ports.comports()]


def plain_serial_open(port, baud, config="8N1"):
    """serial_open(port, baud [, config])"""
    serial = _plain_serial_module()
    if len(config) != 3:
        raise Exception('serial_open() config must be 3 characters: data_bits '
                        '+ parity + stop_bits (e.g. "8N1")')
    if config[0] not in "5678":
        raise Exception(f"serial_open() invalid data bits '{config[0]}' "
                        f"(use 5, 6, 7, or 8)")
    if config[1].upper() not in "NEOMS":
        raise Exception(f"serial_open() invalid parity '{config[1]}' "
                        f"(use N, E, O, M, or S)")
    if config[2] not in "12":
        raise Exception(f"serial_open() invalid stop bits '{config[2]}' (use 1 or 2)")
    try:
        return serial.Serial(port, baud, bytesize=int(config[0]),
                             parity=config[1].upper(), stopbits=int(config[2]),
                             timeout=None)
    except serial.SerialException as error:
        raise Exception(f"serial_open() failed: {error}") from None


def plain_serial_close(port):
    """serial_close(port)"""
    if not port.is_open:
        raise Exception("serial_close() port already closed")
    port.close()


def plain_serial_write(port, data):
    """serial_write(port, data): returns the number of bytes written."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    return _plain_open_port(port, "serial_write").write(data)


def plain_serial_read(port, count):
    """serial_read(port, count): up to count bytes, as text."""
    if count <= 0:
        raise Exception("serial_read() count must be positive")
    _plain_open_port(port, "serial_read")
    data = port.read(1)
    if data and count > 1:
        data += port.read(min(count - 1, port.in_waiting))
    return data.decode("utf-8", "replace")


def plain_serial_read_line(port):
    """serial_read_line(port): one line without its line ending."""
    line = _plain_open_port(port, "serial_read_line").readline()
    if not line:
        return None
    return line.decode("utf-8", "replace").rstrip("\r\n")


def plain_serial_available(port):
    """serial_available(port): true if data is waiting."""
    return _plain_open_port(port, "serial_available").in_waiting > 0


def plain_serial_set_timeout(port, milliseconds):
    """serial_set_timeout(port, ms): 0 = do not wait, -1 = wait forever."""
    _plain_open_port(port, "serial_set_timeout")
    if milliseconds < 0:
        port.timeout = None
    else:
        port.timeout = max(milliseconds, 1) / 1000


def plain_serial_flush(port):
    """serial_flush(port): throw away pending input and output."""
    _plain_open_port(port, "serial_flush")
    port.reset_input_buffer()
    port.reset_output_buffer()


def plain_serial_set_dtr(port, state):
    _plain_open_port(port, "serial_set_dtr").dtr = bool(state)


def plain_serial_set_rts(port, state):
    _plain_open_port(port, "serial_set_rts").rts = bool(state)


def plain_serial_get_signals(port):
    """serial_get_signals(port): table of cts, dsr, ri, dcd."""
    _plain_open_port(port, "serial_get_signals")
    return {"cts": port.cts, "dsr": port.dsr, "ri": port.ri, "dcd": port.cd}


# ---------------------------------------------------------------------------
# Network
# ---------------------------------------------------------------------------

class PlainConnection:
    """A connection or listener made by net_connect/net_listen/net_accept."""
    plain_type = "net_conn"

    def __init__(self, sock, address, protocol, is_server):
        self.sock = sock
        self.address = address
        self.protocol = protocol
        self.is_server = is_server
        self.is_open = True
        self.pending = b""

    def __str__(self):
        state = "open" if self.is_open else "closed"
        return f"<net_conn {self.protocol} {self.address} {state}>"


def _plain_open_conn(conn, name):
    if not conn.is_open:
        raise Exception(f"{name}() connection is closed")
    return conn


def _plain_protocol(protocol, name):
    protocol = protocol.lower()
    if protocol not in ("tcp", "udp"):
        raise Exception(f'{name}() protocol must be "tcp" or "udp"')
    return protocol


def plain_net_connect(host, port, protocol="tcp"):
    """net_connect(host, port [, protocol])"""
    protocol = _plain_protocol(protocol, "net_connect")
    try:
        if protocol == "tcp":
            sock = socket.create_connection((host, port))
        else:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.connect((host, port))
    except OSError as error:
        raise Exception(f"net_connect() failed: {error}") from None
    return PlainConnection(sock, f"{host}:{port}", protocol, False)


def plain_net_close(conn):
    """net_close(conn)"""
    if not conn.is_open:
        raise Exception("net_close() connection already closed")
    conn.is_open = False
    conn.sock.close()


def plain_net_write(conn, data):
    """net_write(conn, data): returns the number of bytes sent."""
    _plain_open_conn(conn, "net_write")
    if isinstance(data, str):
        data = data.encode("utf-8")
    try:
        conn.sock.sendall(data)
    except OSError as error:
        raise Exception(f"net_write() failed: {error}") from None
    return len(data)


def _plain_receive(conn, count, name):
    try:
        data = conn.sock.recv(count)
    except OSError as error:
        raise Exception(f"{name}() failed: {error}") from None
    if not data:
        raise Exception(f"{name}() failed: EOF")
    return data


def plain_net_read(conn, count):
    """net_read(conn, count): up to count bytes, as text."""
    _plain_open_conn(conn, "net_read")
    if count <= 0:
        raise Exception("net_read() count must be positive")
    if conn.pending:
        data, conn.pending = conn.pending[:count], conn.pending[count:]
    else:
        data = _plain_receive(conn, count, "net_read")
    return data.decode("utf-8", "replace")


def plain_net_read_line(conn):
    """net_read_line(conn): one line without its line ending."""
    _plain_open_conn(conn, "net_read_line")
    while b"\n" not in conn.pending:
        conn.pending += _plain_receive(conn, 4096, "net_read_line")
    line, conn.pending = conn.pending.split(b"\n", 1)
    return line.decode("utf-8", "replace").rstrip("\r\n")


def plain_net_set_timeout(conn, milliseconds):
    """net_set_timeout(conn, ms): 0 = do not wait, -1 = wait forever."""
    _plain_open_conn(conn, "net_set_timeout")
    conn.sock.settimeout(None if milliseconds < 0 else milliseconds / 1000)


def plain_net_listen(port, protocol="tcp"):
    """net_listen(port [, protocol]): wait for clients on a port."""
    protocol = _plain_protocol(protocol, "net_listen")
    if protocol == "udp":
        raise Exception("net_listen() failed: listen udp: unknown network udp")
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("", port))
        sock.listen()
    except OSError as error:
        raise Exception(f"net_listen() failed: {error}") from None
    return PlainConnection(sock, f":{port}", protocol, True)


def plain_net_accept(listener):
    """net_accept(listener): wait for a client and return its connection."""
    if not listener.is_server:
        raise Exception("net_accept() can only be called on a listener")
    if not listener.is_open:
        raise Exception("net_accept() listener is closed")
    try:
        sock, (host, port) = listener.sock.accept()[:2]
    except OSError as error:
        raise Exception(f"net_accept() failed: {error}") from None
    return PlainConnection(sock, f"{host}:{port}", listener.protocol, False)

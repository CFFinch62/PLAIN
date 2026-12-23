"""Tests for the PLAIN built-ins that have no one-line Python equivalent.

Those are implemented in stdlib_mapping/plain_runtime.py; the converter
copies the helpers a program uses into its Python output, and turns them
back into the plain built-in names on the way back.
"""

import contextlib
import io
import os
import re
import tempfile
import time
import unittest
from pathlib import Path

from plain_converter.converter.plain_to_python import PlainToPythonConverter
from plain_converter.converter.python_to_plain import PythonToPlainConverter
from plain_converter.stdlib_mapping import (
    RUNTIME_BEGIN, RUNTIME_END, build_runtime, load_plain_to_python,
    runtime_helper_names,
)
from plain_converter.stdlib_mapping import plain_runtime as rt

REPO_ROOT = Path(__file__).resolve().parents[2]


def to_python(source: str) -> str:
    result = PlainToPythonConverter().convert(source)
    assert result.success, result.errors
    compile(result.code, "<converted>", "exec")
    return result.code


def to_plain(source: str) -> str:
    result = PythonToPlainConverter().convert(source)
    assert result.success, result.errors
    return result.code


def run_python(code: str) -> str:
    """Run converted code and return what it printed."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(code, "<converted>", "exec"), {"__name__": "__main__"})
    return out.getvalue()


def captured(func, *args) -> str:
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        func(*args)
    return out.getvalue()


def mapped_names() -> dict[str, dict]:
    flat = {}
    for category, entries in load_plain_to_python().items():
        if category.startswith("_"):
            continue
        for name, entry in entries.items():
            if isinstance(entry, dict):
                flat[name] = entry
    return flat


class TestMappingCoverage(unittest.TestCase):

    def test_runtime_entries_name_real_helpers(self):
        helpers = runtime_helper_names()
        for name, entry in mapped_names().items():
            if entry.get("call_style") == "runtime":
                self.assertIn(entry["python_name"], helpers, name)

    def test_every_helper_is_reachable(self):
        used = {e["python_name"] for e in mapped_names().values()
                if e.get("call_style") == "runtime"}
        # chosen by the converter itself
        used |= {"plain_str", "plain_display", "plain_remove"}
        self.assertEqual(runtime_helper_names() - used, set())

    def test_every_interpreter_builtin_is_mapped(self):
        runtime_dir = REPO_ROOT / "internal" / "runtime"
        if not runtime_dir.is_dir():
            self.skipTest("interpreter source not available")
        builtins = set()
        for path in runtime_dir.glob("builtins*.go"):
            if path.name.endswith("_test.go"):
                continue
            builtins |= set(re.findall(r'^\t\t"([a-z_0-9]+)": \{\s*$',
                                       path.read_text(encoding="utf-8"), re.M))
        self.assertGreater(len(builtins), 100)
        self.assertEqual(sorted(builtins - set(mapped_names())), [])

    def test_all_helpers_extract_to_valid_python(self):
        modules, source = build_runtime(runtime_helper_names())
        header = "".join(f"import {m}\n" for m in sorted(modules - {"serial"}))
        namespace: dict = {}
        exec(compile(header + source, "<runtime>", "exec"), namespace)
        for name in runtime_helper_names():
            self.assertTrue(callable(namespace[name]), name)

    def test_only_needed_helpers_are_copied(self):
        modules, source = build_runtime({"plain_split_path"})
        self.assertIn("def plain_split_path", source)
        self.assertNotIn("def plain_text_at", source)
        self.assertNotIn("socket", modules)
        self.assertTrue(source.startswith(RUNTIME_BEGIN))
        self.assertTrue(source.endswith(RUNTIME_END))


class TestHelperBehaviour(unittest.TestCase):
    """Expected values below are what the PLAIN interpreter produces."""

    def tearDown(self):
        rt.plain_set_float_precision(-1)

    def test_text_form_of_values(self):
        cases = [
            (None, "null"), (True, "true"), (False, "false"), (42, "42"),
            (1.0, "1"), (2.5, "2.5"), (0.1, "0.1"), (1000000.0, "1e+06"),
            (123456.0, "123456"), (123456789.0, "1.23456789e+08"),
            (0.000001, "1e-06"), (0.0001, "0.0001"), (1e21, "1e+21"),
            ([1.0, "a", True, None], "[1, a, true, null]"),
            ({"k": 2.0}, '{"k": 2}'),
        ]
        for value, expected in cases:
            self.assertEqual(rt.plain_str(value), expected, repr(value))

    def test_float_precision(self):
        rt.plain_set_float_precision(2)
        self.assertEqual(rt.plain_str(3.14159), "3.14")
        self.assertEqual(captured(rt.plain_display, "x", 2.5), "x 2.50\n")
        rt.plain_set_float_precision(-1)
        self.assertEqual(rt.plain_str(3.14159), "3.14159")

    def test_type_of(self):
        cases = [(1, "integer"), (1.5, "float"), ("a", "string"),
                 (True, "boolean"), (None, "null"), ([1], "list"),
                 ({"a": 1}, "table"), (len, "task")]
        for value, expected in cases:
            self.assertEqual(rt.plain_type_of(value), expected, repr(value))

    def test_split_path(self):
        self.assertEqual(rt.plain_split_path("dir/file.tar.gz"), ["dir", "file.tar.gz"])
        self.assertEqual(rt.plain_split_path("file"), ["", "file"])
        self.assertEqual(rt.plain_split_path("/a/b/c.txt"), ["/a/b", "c.txt"])

    def test_file_handles(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "h.txt")
            handle = rt.plain_open(path, "w")
            rt.plain_write_line(handle, "hello")
            rt.plain_write(handle, "more")
            rt.plain_close(handle)
            handle = rt.plain_open(path, "r")
            self.assertEqual(rt.plain_read_line(handle), "hello")
            self.assertEqual(rt.plain_read_line(handle), "more")
            self.assertIsNone(rt.plain_read_line(handle))
            rt.plain_close(handle)
            handle = rt.plain_open(path, "rb")
            self.assertEqual(rt.plain_read_bytes(handle, 5), b"hello")
            rt.plain_close(handle)
            with self.assertRaises(Exception):
                rt.plain_open(path, "x")

    def test_console_escape_sequences(self):
        self.assertEqual(captured(rt.plain_clear), "\033[2J\033[H")
        self.assertEqual(captured(rt.plain_text_at, 3, 2, "at"), "\033[2;3Hat")
        self.assertEqual(captured(rt.plain_text_color, "green", "blue"),
                         "\033[32m\033[44m")
        self.assertEqual(captured(rt.plain_text_color_rgb, 1, 2, 3),
                         "\033[38;2;1;2;3m")
        self.assertEqual(captured(rt.plain_text_reset), "\033[0m")
        self.assertEqual(
            captured(rt.plain_draw_box, 1, 1, 5, 3),
            "\033[1;1H┌───┐\033[2;1H│\033[2;5H│\033[3;1H└───┘")
        with self.assertRaises(Exception):
            rt.plain_text_color("bright_red")

    def test_key_and_mouse_decoding(self):
        keys = [(b"a", "a"), (b"\x1b[A", "UP"), (b"\r", "ENTER"), (b"\t", "TAB"),
                (b"\x7f", "BACKSPACE"), (b"\x1bOP", "F1"), (b"\x1b[15~", "F5"),
                (b"\x01", "CTRL_A"), (b" ", "SPACE"), (b"\x1b[3~", "DEL"),
                (b"\x1b", "ESCAPE")]
        for data, expected in keys:
            self.assertEqual(rt._plain_decode_input(data)[0], expected, data)
        _, mouse = rt._plain_decode_input(b"\x1b[<0;10;5M")
        self.assertEqual(mouse, {"type": "mouse", "action": "press",
                                 "button": "left", "x": 10, "y": 5})
        _, mouse = rt._plain_decode_input(b"\x1b[<0;10;5m")
        self.assertEqual(mouse["action"], "release")

    def test_timers(self):
        ticks = []
        timer = rt.plain_create_timer(10, lambda: ticks.append("tick"))
        once = rt.plain_create_timeout(15, lambda t, elapsed: ticks.append("once"))
        rt.plain_start_timer(timer)
        rt.plain_start_timer(once)
        time.sleep(0.12)
        rt.plain_stop_timer(timer)
        count = len(ticks)
        time.sleep(0.05)
        self.assertEqual(len(ticks), count)          # stopped means stopped
        self.assertEqual(ticks.count("once"), 1)
        self.assertGreaterEqual(ticks.count("tick"), 3)

    def test_network_loopback(self):
        listener = rt.plain_net_listen(0)
        port = listener.sock.getsockname()[1] if hasattr(listener, "sock") else None
        if port is None:
            self.skipTest("listener does not expose its port")
        client = rt.plain_net_connect("127.0.0.1", port)
        server = rt.plain_net_accept(listener)
        rt.plain_net_set_timeout(server, 500)
        rt.plain_net_write(client, "hello\nworld")
        self.assertEqual(rt.plain_net_read_line(server), "hello")
        self.assertEqual(rt.plain_net_read(server, 5), "world")
        self.assertEqual(rt.plain_type_of(client), "net_conn")
        for conn in (client, server, listener):
            rt.plain_net_close(conn)


class TestPlainToPython(unittest.TestCase):

    def test_helper_is_copied_into_the_output(self):
        code = to_python('draw_box(1, 1, 5, 3)')
        self.assertIn(RUNTIME_BEGIN, code)
        self.assertIn("def plain_draw_box(", code)
        self.assertNotIn("def plain_net_connect(", code)
        self.assertIn("plain_draw_box(1, 1, 5, 3)", code.split(RUNTIME_END)[1])
        self.assertIn("┌───┐", run_python(code))

    def test_no_helper_block_when_not_needed(self):
        self.assertNotIn(RUNTIME_BEGIN, to_python('display("hi")'))

    def test_no_warning_for_helper_builtins(self):
        result = PlainToPythonConverter().convert('text_at(1, 1, "x")\ncursor_hide()')
        self.assertEqual([w for w in result.warnings if "no Python equivalent" in str(w)], [])

    def test_task_passed_as_callback(self):
        code = to_python(
            'task OnTick()\n    display("t")\n\n'
            'task Main()\n    var t = create_timer(500, OnTick)\n')
        self.assertIn("plain_create_timer(500, on_tick)", code)

    def test_timer_program_runs(self):
        code = to_python(
            'var count = 0\n\n'
            'task OnTick with (timer, elapsed)\n'
            '    count = count + 1\n'
            '    display("tick", count)\n'
            '    if count >= 3\n'
            '        stop_events()\n\n'
            'task Main()\n'
            '    var t = create_timer(10, OnTick)\n'
            '    start_timer(t)\n'
            '    wait_for_events()\n')
        self.assertEqual(run_python(code), "tick 1\ntick 2\ntick 3\n")

    def test_float_precision_program(self):
        code = to_python(
            'set_float_precision(2)\n'
            'display(3.14159, v"pi is {3.14159}", "x" & 2.5, to_string(1.5))\n')
        self.assertEqual(run_python(code), "3.14 pi is 3.14 x2.50 1.50\n")
        rt.plain_set_float_precision(-1)

    def test_display_output_matches_plain(self):
        code = to_python(
            'var score = 85.0\n'
            'var ok = true\n'
            'var names = ["a", "b"]\n'
            'display("Score:", score, ok, names, null, 10 / 4, 10 / 5)\n'
            'display(v"{score} {ok} {names}")\n'
            'display("r: " & score & " " & ok & " " & {"k": 1.0})\n'
            'display(to_string(score) & to_string(ok))\n')
        self.assertEqual(
            run_python(code),
            'Score: 85 true [a, b] null 2.5 2\n'
            '85 true [a, b]\n'
            'r: 85 true {"k": 1}\n'
            '85true\n')

    def test_text_and_whole_numbers_keep_print(self):
        code = to_python(
            'fxd limit as integer = 10\n'
            'var who = "Ann"\n'
            'var count = 0\n'
            'count = count + 1\n'
            'loop i from 1 to 3\n'
            '    display(who, i, count * 2, limit, len(who))\n'
            'display(v"{who} has {count}")\n'
            'display("n=" & count)\n')
        self.assertNotIn(RUNTIME_BEGIN, code)
        self.assertIn('print(who, i, count * 2, LIMIT, len(who))', code)
        self.assertIn('print(f"{who} has {count}")', code)
        self.assertIn('print("n=" + str(count))', code)

    def test_variable_that_may_hold_other_values_is_converted(self):
        # count becomes a float, flag is a parameter: neither is certain
        code = to_python(
            'var count = 0\n'
            'count = count + 0.5\n\n'
            'task Show with (flag)\n'
            '    display(count, flag)\n')
        self.assertIn('plain_display(count, flag)', code)

    def test_from_hex_and_from_bin(self):
        code = to_python(
            'display(from_hex("48 69"), from_bin("01001000 01101001"))\n'
            'display(to_string("FF"))\n')
        self.assertEqual(run_python(code), 'Hi Hi\nFF\n')

    def test_to_hex_and_to_bin_match_plain(self):
        code = to_python(
            'display(to_hex(255), to_hex(-42), to_hex(true), to_hex("Hi"))\n'
            'display(to_bin(5), to_bin(-5), to_bin(false), to_bin("Hi"))\n'
            'display(from_hex(to_hex("café")), from_bin(to_bin("café")))\n'
            'display(to_hex("café!"), to_bin("é!"))\n')
        self.assertEqual(
            run_python(code),
            'FF -2A 1 48 69\n101 -101 0 01001000 01101001\ncafé café\n'
            '63 61 66 E9 21 11101001 00100001\n')

    def test_remove_from_table(self):
        code = to_python(
            'var t = {"a": 1, "b": 2}\nremove(t, "b")\n'
            'var l = [1, 2, 3]\nremove(l, 2)\ndisplay(t, l)\n')
        self.assertIn('l.remove(2)', code)
        self.assertEqual(run_python(code), '{"a": 1} [1, 3]\n')
        self.assertIn('remove(t, "b")', to_plain(code))

    def test_nested_task_assigning_outer_variable(self):
        code = to_python(
            'var total = 0\n\n'
            'task Main()\n'
            '    var n = 0\n'
            '    task Bump()\n'
            '        n = n + 1\n'
            '        total = total + 1\n'
            '    Bump()\n'
            '    Bump()\n'
            '    display(n, total)\n')
        self.assertIn('nonlocal n', code)
        self.assertIn('global total', code)
        self.assertEqual(run_python(code), '2 2\n')

    def test_one_line_builtins(self):
        self.assertIn("open(p, 'rb').read()", to_python('var p = "f"\nvar b = read_binary(p)'))
        self.assertIn("os.path.dirname(os.path.abspath(__file__))",
                      to_python('var d = script_dir()'))


class TestPythonToPlain(unittest.TestCase):

    def test_helper_block_is_left_out(self):
        python = to_python('task Main()\n    text_color("red")\n    draw_box(1, 1, 5, 3)\n')
        plain = to_plain(python)
        self.assertEqual(
            plain.strip(),
            'task Main()\n    text_color("red")\n    draw_box(1, 1, 5, 3)')

    def test_helper_names_without_the_block(self):
        self.assertIn("cursor_pos(1, 2)", to_plain("plain_cursor_pos(1, 2)"))
        self.assertIn("display(x)", to_plain("x = 1\nplain_display(x)"))
        self.assertIn("to_string(x)", to_plain("x = 1\ny = plain_str(x)"))

    def test_text_conversion_is_implicit_in_plain(self):
        plain = to_plain(
            'score = 85.0\n'
            'print(f"scored {plain_str(score)}")\n'
            'print("r: " + plain_str(score) + plain_str(score > 1))\n'
            'plain_display(score)\n')
        self.assertIn('display(v"scored {score}")', plain)
        self.assertIn('display("r: " & score & (score > 1))', plain)
        self.assertIn('display(score)', plain)

    def test_function_passed_as_callback(self):
        plain = to_plain(
            "def on_tick():\n    print('t')\n\n"
            "t = plain_create_timer(500, on_tick)\n")
        self.assertIn("create_timer(500, OnTick)", plain)

    def test_whole_file_idioms(self):
        cases = [
            ("s = open(p).read()", "read_file(p)"),
            ("s = open(p).read().splitlines()", "read_lines(p)"),
            ("open(p, 'w').write(s)", "write_file(p, s)"),
            ("open(p, 'a').write(s)", "append_file(p, s)"),
            ("b = open(p, 'rb').read()", "read_binary(p)"),
            ("open(p, 'wb').write(b)", "write_binary(p, b)"),
            ("d = os.path.dirname(os.path.abspath(__file__))", "script_dir()"),
            ("e = os.path.splitext(p)[1]", "get_extension(p)"),
        ]
        for python, expected in cases:
            self.assertIn(expected, to_plain("import os\np = 'f'\n" + python), python)

    def test_round_trip_keeps_builtin_calls(self):
        source = (
            'var count = 0\n\n'
            'task OnTick with (timer, elapsed)\n'
            '    count = count + 1\n\n'
            'task Main()\n'
            '    clear()\n'
            '    var t = create_timer(50, OnTick)\n'
            '    start_timer(t)\n'
            '    var h = open("out.txt", "w")\n'
            '    write_line(h, "hello")\n'
            '    close(h)\n'
            '    display(type_of(t), split_path("/a/b"))\n')
        plain = to_plain(to_python(source))
        for call in ('clear()', 'create_timer(50, OnTick)', 'start_timer(t)',
                     'open("out.txt", "w")', 'write_line(h, "hello")', 'close(h)',
                     'type_of(t)', 'split_path("/a/b")'):
            self.assertIn(call, plain)
        self.assertNotIn("plain_", plain)


if __name__ == "__main__":
    unittest.main()

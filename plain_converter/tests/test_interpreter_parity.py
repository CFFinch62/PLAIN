"""Regression tests: the converter must accept the same PLAIN the real
interpreter accepts, and must only emit PLAIN the interpreter accepts.

Each case here was a construct that the Go parser (internal/parser) handles
but the converter either rejected or converted incorrectly.
"""

import unittest

from plain_converter.converter.plain_to_python import PlainToPythonConverter
from plain_converter.converter.python_to_plain import PythonToPlainConverter


def to_python(source: str) -> str:
    result = PlainToPythonConverter().convert(source)
    assert result.success, result.errors
    compile(result.code, "<converted>", "exec")  # must be valid Python
    return result.code


def to_plain(source: str) -> str:
    result = PythonToPlainConverter().convert(source)
    assert result.success, result.errors
    return result.code


class TestPlainSyntaxCoverage(unittest.TestCase):
    """PLAIN -> Python: syntax the converter used to reject."""

    def test_power_and_integer_division(self):
        code = to_python('var a = 2 ** 8\nvar b = 7 // 2')
        self.assertIn('a = 2 ** 8', code)
        self.assertIn('b = 7 // 2', code)

    def test_concat_assign(self):
        code = to_python('var s = "a"\ns &= "b"')
        self.assertIn('s += "b"', code)

    def test_trailing_comment(self):
        code = to_python('var speed = 6.8    rem: knots')
        self.assertIn('speed = 6.8', code)
        self.assertIn('# knots', code)

    def test_multiline_list_and_table(self):
        code = to_python('var colors = [\n    "red",\n    "green"\n]\n'
                         'var t = {\n    "a": 1,\n    "b": 2\n}')
        self.assertIn('colors = ["red", "green"]', code)
        self.assertIn('t = {"a": 1, "b": 2}', code)

    def test_record_literal(self):
        code = to_python('record Person:\n    name as string\n    age as integer\n'
                         'var p = Person(name: "Al", age: 3)')
        self.assertIn('p = Person(name="Al", age=3)', code)

    def test_infinite_loop(self):
        code = to_python('task Main()\n    loop\n        exit')
        self.assertIn('while True:', code)
        self.assertIn('break', code)

    def test_single_line_if_else(self):
        code = to_python('task Main()\n    var y = 1\n'
                         '    if y > 5 then display("big") else display("small")')
        self.assertIn('if y > 5:\n        print("big")\n    else:\n        print("small")', code)

    def test_handle_as_type_binds_message(self):
        code = to_python('task Main()\n    attempt\n        abort "x"\n'
                         '    handle err as string\n        display(err)')
        self.assertIn('except Exception as err:', code)
        self.assertIn('err = str(err)', code)

    def test_handle_patterns(self):
        code = to_python('task Main()\n    attempt\n        abort "x"\n'
                         '    handle "not found"\n        display("a")\n'
                         '    handle err\n        display(err)')
        self.assertIn('if "not found" in str(_err):', code)
        self.assertIn('err = str(_err)', code)

    def test_handle_patterns_without_catch_all_reraises(self):
        code = to_python('task Main()\n    attempt\n        abort "x"\n'
                         '    handle "not found"\n        display("a")')
        self.assertIn('raise', code)

    def test_colon_keywords_are_plain_names_without_colon(self):
        # `tasks`, `modules`, `use` are only keywords when written `tasks:`
        code = to_python('var tasks = [1, 2]\nvar modules = 3')
        self.assertIn('tasks = [1, 2]', code)
        self.assertIn('modules = 3', code)

    def test_keywords_are_case_sensitive(self):
        code = to_python('task Swap with (a, b)\n    display(a)\n\ntask Main()\n    Swap(1, 2)')
        self.assertIn('def swap(a, b):', code)

    def test_comment_between_if_and_else(self):
        code = to_python('task Main()\n    if true\n        display(1)\n'
                         '    rem: otherwise\n    else\n        display(2)')
        self.assertIn('else:', code)

    def test_record_based_on_inside_body(self):
        code = to_python('record Animal:\n    name as string\n\n'
                         'record Dog:\n    based on Animal\n    breed as string')
        self.assertIn('class Dog(Animal):', code)


class TestPlainSemantics(unittest.TestCase):
    """PLAIN -> Python: output that was valid Python but meant something else."""

    def test_grouping_is_preserved(self):
        self.assertIn('x = (1 + 2) * 3', to_python('var x = (1 + 2) * 3'))
        self.assertIn('x = 10 - (4 - 1)', to_python('var x = 10 - (4 - 1)'))

    def test_power_is_right_associative(self):
        self.assertIn('x = 2 ** 3 ** 2', to_python('var x = 2 ** 3 ** 2'))
        self.assertIn('x = (2 ** 3) ** 2', to_python('var x = (2 ** 3) ** 2'))

    def test_unary_minus_binds_tighter_than_power(self):
        # PLAIN: -2 ** 2 is 4; Python: -2 ** 2 is -4
        self.assertIn('x = (-2) ** 2', to_python('var x = -2 ** 2'))

    def test_not_binds_tighter_than_comparison(self):
        # PLAIN: not a == b means (not a) == b
        self.assertIn('x = (not a) == b', to_python('var x = not a == b'))
        # Python's own `not a == b` already means not (a == b)
        self.assertIn('x = not a == b', to_python('var x = not (a == b)'))

    def test_concat_binds_looser_than_plus(self):
        self.assertIn('s = "n" + str(1 + 2)', to_python('var s = "n" & 1 + 2'))

    def test_concat_converts_values_to_text(self):
        self.assertIn('"Age: " + plain_str(age)', to_python('var s = "Age: " & age'))

    def test_string_escapes(self):
        self.assertIn(r'"a\tb\n"', to_python(r'var s = "a\tb\n"'))
        self.assertIn(r'"say \"hi\""', to_python(r'var s = "say \"hi\""'))

    def test_vstring_expression_is_converted(self):
        code = to_python(r'var s = v"Name: {person[\"name\"]} ({len(items)})"')
        self.assertIn("f\"Name: {plain_str(person['name'])} ({len(items)})\"", code)

    def test_constant_references_use_python_name(self):
        code = to_python('fxd limit as integer = 10\n\ntask Main()\n    display(limit)')
        self.assertIn('LIMIT: Final[int] = 10', code)
        self.assertIn('print(LIMIT)', code)

    def test_global_reassignment_declares_global(self):
        code = to_python('var count = 0\n\ntask Bump()\n    count = count + 1')
        self.assertIn('global count', code)

    def test_local_var_does_not_declare_global(self):
        code = to_python('var count = 0\n\ntask Bump()\n    var count = 5\n    count = 6')
        self.assertNotIn('global', code)

    def test_python_keyword_names_are_renamed(self):
        code = to_python('task Assert with (ok)\n    display(ok)\n\n'
                         'task Main()\n    var class = 1\n    Assert(class)')
        self.assertIn('def assert_(ok):', code)
        self.assertIn('class_ = 1', code)
        self.assertIn('assert_(class_)', code)

    def test_counting_down_includes_end(self):
        code = to_python('task Main()\n    loop i from 10 to 1 step -1\n        display(i)')
        self.assertIn('range(10, 1 - 1, -1)', code)

    def test_table_dot_access(self):
        code = to_python('task Main()\n    var p = {"age": 3}\n    display(p.age)')
        self.assertIn('p["age"]', code)

    def test_clear_has_no_stray_call(self):
        self.assertTrue(to_python('clear()').rstrip().endswith("plain_clear()"))

    def test_unmapped_builtin_warns(self):
        result = PlainToPythonConverter().convert('no_such_builtin(1, 2)')
        self.assertTrue(any('no_such_builtin' in str(w) for w in result.warnings))


class TestPythonToValidPlain(unittest.TestCase):
    """Python -> PLAIN: output the interpreter used to reject or misread."""

    def test_elif_nests_inside_else(self):
        code = to_plain('if x > 0:\n    y = 1\nelif x == 0:\n    y = 0\nelse:\n    y = -1')
        self.assertNotIn('else if', code)

    def test_string_quotes_are_escaped(self):
        self.assertIn(r'"say \"hi\""', to_plain('s = "say \\"hi\\""'))

    def test_fstring_inner_quotes_are_escaped(self):
        code = to_plain('s = f"Name: {person[\'name\']}"')
        self.assertIn(r'v"Name: {person[\"name\"]}"', code)

    def test_grouping_is_preserved(self):
        self.assertIn('x = (1 + 2) * 3', to_plain('x = (1 + 2) * 3'))
        self.assertIn('ok = (a or b) and c', to_plain('ok = (a or b) and c'))

    def test_not_needs_parentheses_in_plain(self):
        self.assertIn('ok = not (a == b)', to_plain('ok = not a == b'))

    def test_negated_power(self):
        # Python: -x ** 2 is -(x ** 2); PLAIN would read it as (-x) ** 2
        self.assertIn('y = -(x ** 2)', to_plain('y = -x ** 2'))

    def test_chained_comparison(self):
        self.assertIn('ok = 0 < x and x < 10', to_plain('ok = 0 < x < 10'))

    def test_isinstance(self):
        self.assertIn('ok = is_int(x)', to_plain('ok = isinstance(x, int)'))

    def test_slice_to_substring(self):
        self.assertIn('t = substring(s, 0, 5)', to_plain('t = s[:5]'))
        self.assertIn('t = substring(s, 2, len(s))', to_plain('t = s[2:]'))

    def test_negative_index(self):
        self.assertIn('t = xs[len(xs) - 1]', to_plain('t = xs[-1]'))

    def test_except_name_is_bound(self):
        code = to_plain('try:\n    f()\nexcept Exception as e:\n    print(e)')
        self.assertIn('handle e\n', code)

    def test_main_guard_does_not_run_main_twice(self):
        code = to_plain('def main():\n    print("hi")\n\n'
                        'if __name__ == "__main__":\n    main()')
        self.assertNotIn('\nMain()', code)

    def test_plain_keyword_names_are_renamed(self):
        code = to_plain('step = 2\nprint(step)')
        self.assertIn('var step_ = 2', code)
        self.assertIn('display(step_)', code)

    def test_random_choice(self):
        self.assertIn('c = random_choice(xs)',
                      to_plain('import random\nc = random.choice(xs)'))

    def test_sleep_seconds_to_milliseconds(self):
        self.assertIn('sleep(500)', to_plain('import time\ntime.sleep(0.5)'))


if __name__ == "__main__":
    unittest.main()

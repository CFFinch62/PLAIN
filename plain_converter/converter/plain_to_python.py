"""
PLAIN to Python code converter.

Parses PLAIN source code using the PLAIN parser and generates
equivalent Python code. Handles variables, tasks, control flow,
expressions, error handling, and stdlib mapping.
"""

import json
import keyword
from pathlib import Path

from plain_converter.converter.plain_parser import (
    parse_plain, Parser, Precedence, TokenType, Node,
    Program, Statement, Expression, BlockStatement,
    VarStatement, FxdStatement, AssignStatement, ExpressionStatement,
    DeliverStatement, AbortStatement, SwapStatement, ExitStatement,
    ContinueStatement, CommentStatement,
    IfStatement, ChooseStatement, ChoiceClause, LoopStatement,
    TaskStatement, AttemptStatement, HandleClause,
    RecordStatement, RecordField, UseStatement,
    Identifier, IntegerLiteral, FloatLiteral, StringLiteral,
    InterpolatedString, BooleanLiteral, NullLiteral,
    ListLiteral, TableLiteral,
    PrefixExpression, InfixExpression, CallExpression,
    IndexExpression, DotExpression, RecordLiteral,
)


def safe_name(name: str) -> str:
    """Make a PLAIN name safe to use as a Python identifier."""
    if keyword.iskeyword(name):
        return name + "_"
    return name


# Python binding strength of the operators we emit (higher binds tighter)
_PY_PREC = {
    "or": 1, "and": 2, "not": 3,
    "==": 4, "!=": 4, "<": 4, ">": 4, "<=": 4, ">=": 4,
    "+": 5, "-": 5,
    "*": 6, "/": 6, "//": 6, "%": 6,
    "neg": 7,
    "**": 8,
}
_ATOM_PREC = 10

# PLAIN operator -> Python operator
_OP_MAP = {
    "&": "+",       # String concatenation
    "=": "==",      # Lenient: `if x = 1`
    "^": "**",
}
from plain_converter.utils.naming import (
    plain_task_to_python_func, to_snake_case, strip_type_prefix,
)
from plain_converter.utils.warnings import ConversionResult, WarningCategory
from plain_converter.utils.formatting import INDENT, format_output, find_long_lines
from plain_converter.stdlib_mapping import build_runtime, load_plain_to_python


class PlainToPythonConverter:
    """Converts PLAIN source code to Python."""

    # Mapping of PLAIN type names to Python type names
    PLAIN_TO_PYTHON_TYPES = {
        "integer": "int", "int": "int",
        "float": "float", "flt": "float",
        "string": "str", "str": "str",
        "boolean": "bool", "bln": "bool",
        "list": "list", "lst": "list",
        "table": "dict", "tbl": "dict",
    }

    def __init__(self, preserve_comments: bool = True, strict: bool = False):
        self.preserve_comments = preserve_comments
        self.strict = strict
        self.result = ConversionResult(code="")
        self.stdlib_map = load_plain_to_python()
        self._stdlib_flat: dict[str, dict] = {}
        self._flatten_stdlib()
        self._imports: set[str] = set()
        self._typing_imports: set[str] = set()
        self._user_imports: list[str] = []  # from use: blocks, in order
        self._user_modules: set[str] = set()  # module names from use: blocks
        self._has_main = False
        self._constants: dict[str, str] = {}   # fxd name -> Python name
        self._table_names: set[str] = set()    # variables known to hold tables
        self._globals: set[str] = set()        # variables declared outside any task
        self._known_tasks: set[str] = set()    # tasks defined or imported here
        self._warned_calls: set[str] = set()
        self._runtime_used: set[str] = set()   # plain_runtime helpers to copy in
        self._value_names: set[str] = set()    # variable and parameter names
        self._text_names: set[str] = set()     # variables that only ever hold text
        self._int_names: set[str] = set()      # ... or only whole numbers
        self._enclosing_locals: list[set[str]] = []  # locals of tasks being converted
        self._bindings: dict[str, list] = {}   # name -> every value given to it
        self._fstring_depth = 0
        self._err_counter = 0

    def _flatten_stdlib(self) -> None:
        """Flatten the stdlib mapping for quick lookup."""
        for category_name, category in self.stdlib_map.items():
            if category_name.startswith("_"):
                continue
            if isinstance(category, dict):
                for func_name, entry in category.items():
                    if isinstance(entry, dict):
                        self._stdlib_flat[func_name] = entry

    def _plain_type_to_python(self, plain_type: str) -> str:
        """Convert a PLAIN type name to Python type name."""
        return self.PLAIN_TO_PYTHON_TYPES.get(plain_type.lower(), plain_type)

    def convert(self, source: str) -> ConversionResult:
        """Convert PLAIN source code to Python."""
        self.result = ConversionResult(code="")
        self._imports = set()
        self._typing_imports = set()
        self._user_imports = []
        self._user_modules = set()
        self._has_main = False
        self._constants = {}
        self._table_names = set()
        self._known_tasks = set()
        self._warned_calls = set()
        self._runtime_used = set()
        self._value_names = set()
        self._text_names = set()
        self._int_names = set()
        self._enclosing_locals = []
        self._bindings = {}
        self._fstring_depth = 0
        self._err_counter = 0

        program, errors = parse_plain(source)
        self._prescan(program)
        self._find_text_names()
        self._globals = {
            stmt.name for stmt in program.statements
            if isinstance(stmt, VarStatement)
        }
        for err in errors:
            self.result.add_error(f"Parse error: {err}")
        if errors and self.strict:
            return self.result

        lines: list[str] = []
        for stmt in program.statements:
            converted = self._convert_statement(stmt, 0)
            if converted:
                lines.append(converted)

        # Build final output
        output_parts: list[str] = []

        # Imports (typing first, then stdlib, then user imports)
        has_imports = bool(self._imports) or bool(self._typing_imports) or bool(self._user_imports)
        if self._typing_imports:
            typing_names = ", ".join(sorted(self._typing_imports))
            output_parts.append(f"from typing import {typing_names}")
        runtime_modules, runtime_source = build_runtime(self._runtime_used)
        self._imports |= runtime_modules
        has_imports = has_imports or bool(self._imports)
        if self._imports:
            for imp in sorted(self._imports):
                output_parts.append(f"import {imp}")
        if self._user_imports:
            for imp_line in self._user_imports:
                output_parts.append(imp_line)
        if has_imports:
            output_parts.append("")

        # Python versions of the PLAIN built-ins this program uses
        if runtime_source:
            if has_imports:
                output_parts.append("")
            output_parts.append(runtime_source)
            output_parts.append("")
            output_parts.append("")

        # Main code
        output_parts.append("\n\n".join(lines))

        # Add if __name__ == "__main__" guard if there's a main function
        if self._has_main:
            output_parts.append("")
            output_parts.append("")
            output_parts.append('if __name__ == "__main__":')
            output_parts.append(f"{INDENT}main()")

        self.result.code = format_output("\n".join(output_parts))
        self.result.increment_stat("statements_converted", len(program.statements))

        # Warn about overly long lines
        for line_num, length, line_text in find_long_lines(self.result.code):
            self.result.add_warning(
                WarningCategory.STYLE,
                f"Line exceeds {88} characters ({length} chars)",
                line=line_num,
                source_code=line_text.strip()[:60],
                suggestion="Consider breaking this line into multiple lines",
            )

        return self.result

    def _prescan(self, node) -> None:
        """Collect constant names and task names before converting, so that
        uses which appear before the definition are converted consistently."""
        if isinstance(node, (VarStatement, FxdStatement)):
            declared = (node.type_name or "").lower()
            if (isinstance(node.value, TableLiteral) or declared in ("table", "tbl")
                    or strip_type_prefix(node.name)[1] == "table"):
                self._table_names.add(node.name)
            self._value_names.add(node.name)
            self._bindings.setdefault(node.name, []).append(node.value)
        if isinstance(node, AssignStatement) and isinstance(node.name, Identifier):
            # `&=` always leaves text; other compound forms (and plain
            # assignment) leave text only if the value is text
            value = StringLiteral(value="") if node.compound_op == "&" else node.value
            if node.compound_op not in (None, "&", "+"):
                value = None
            self._bindings.setdefault(node.name.value, []).append(value)
        if isinstance(node, LoopStatement) and node.variable:
            # A counting loop's variable takes its kind from where it starts
            # and what it steps by; one that walks a list could be anything
            if node.iterable is not None or node.start is None:
                given = [None]
            else:
                given = [node.start] + ([node.step] if node.step is not None else [])
            self._bindings.setdefault(node.variable, []).extend(given)
        if isinstance(node, SwapStatement):
            for side in (node.left, node.right):
                if isinstance(side, Identifier):
                    self._bindings.setdefault(side.value, []).append(None)
        if isinstance(node, TaskStatement):
            self._value_names.update(name for name, _ in node.parameters)
            for name, _ in node.parameters:
                self._bindings.setdefault(name, []).append(None)
        if isinstance(node, FxdStatement):
            self._constants[node.name] = safe_name(node.name.upper())
        elif isinstance(node, TaskStatement):
            self._known_tasks.add(node.name)
        elif isinstance(node, UseStatement):
            for task_path in node.tasks:
                self._known_tasks.add(task_path.split(".")[-1])
        if isinstance(node, Node):
            for value in vars(node).values():
                self._prescan(value)
        elif isinstance(node, (list, tuple)):
            for item in node:
                self._prescan(item)

    def _find_text_names(self) -> None:
        """Work out which variables only ever hold text, so that showing
        them needs no conversion. A name counts only if every value given
        to it anywhere in the file is certainly text."""
        # Start by assuming every variable qualifies, then drop the ones
        # with a value that does not, until nothing more changes. (Starting
        # from the other end would never accept `count = count + 1`.)
        for names, check in ((self._text_names, self._is_text),
                             (self._int_names, self._is_whole_number)):
            names.update(self._bindings)
            changed = True
            while changed:
                changed = False
                for name in list(names):
                    if not all(check(v) for v in self._bindings[name]):
                        names.discard(name)
                        changed = True

    # ---- Statement Conversion ----

    def _convert_statement(self, stmt: Statement, indent: int) -> str:
        """Convert a statement to Python code."""
        prefix = INDENT * indent
        if isinstance(stmt, TaskStatement):
            return self._convert_task(stmt, indent)
        if isinstance(stmt, VarStatement):
            return self._convert_var(stmt, prefix)
        if isinstance(stmt, FxdStatement):
            return self._convert_fxd(stmt, prefix)
        if isinstance(stmt, AssignStatement):
            return self._convert_assign(stmt, prefix)
        if isinstance(stmt, ExpressionStatement):
            return f"{prefix}{self._convert_expr(stmt.expression)}"
        if isinstance(stmt, DeliverStatement):
            return self._convert_deliver(stmt, prefix)
        if isinstance(stmt, AbortStatement):
            return self._convert_abort(stmt, prefix)
        if isinstance(stmt, IfStatement):
            return self._convert_if(stmt, indent)
        if isinstance(stmt, ChooseStatement):
            return self._convert_choose(stmt, indent)
        if isinstance(stmt, LoopStatement):
            return self._convert_loop(stmt, indent)
        if isinstance(stmt, AttemptStatement):
            return self._convert_attempt(stmt, indent)
        if isinstance(stmt, SwapStatement):
            return self._convert_swap(stmt, prefix)
        if isinstance(stmt, ExitStatement):
            return f"{prefix}break"
        if isinstance(stmt, ContinueStatement):
            return f"{prefix}continue"
        if isinstance(stmt, CommentStatement):
            if self.preserve_comments and stmt.text:
                if stmt.is_block:
                    # Multi-line note: block → multi-line # comments
                    comment_lines = []
                    for line in stmt.text.splitlines():
                        stripped = line.strip()
                        if stripped:
                            comment_lines.append(f"{prefix}# {stripped}")
                        else:
                            comment_lines.append(f"{prefix}#")
                    return "\n".join(comment_lines) if comment_lines else ""
                return f"{prefix}# {stmt.text}"
            return ""
        if isinstance(stmt, RecordStatement):
            return self._convert_record(stmt, indent)
        if isinstance(stmt, UseStatement):
            self._convert_use_statement(stmt)
            return ""
        self.result.add_warning(
            WarningCategory.UNSUPPORTED_FEATURE,
            f"Unknown statement type: {type(stmt).__name__}"
        )
        return ""

    def _convert_use_statement(self, stmt: UseStatement) -> None:
        """Convert a use: block into Python import statements.

        - assemblies: are declarative markers; skip them
        - modules: X → import X
        - modules: X.Y → from X import Y
        - tasks: X.TaskName → from X import task_name  (snake_case)
        - tasks: X.Y.TaskName → from X.Y import task_name
        """
        # assemblies are declarative only — no Python equivalent

        # Track module names for qualified call conversion
        for mod_path in stmt.modules:
            # Store both the full path and the last component (the imported name)
            parts = mod_path.split(".")
            self._user_modules.add(parts[-1] if len(parts) > 1 else mod_path)

        for mod_path in stmt.modules:
            parts = mod_path.split(".")
            if len(parts) == 1:
                imp_line = f"import {mod_path}"
            else:
                # e.g. mathlib.geometry → from mathlib import geometry
                parent = ".".join(parts[:-1])
                child = parts[-1]
                imp_line = f"from {parent} import {child}"
            if imp_line not in self._user_imports:
                self._user_imports.append(imp_line)

        for task_path in stmt.tasks:
            parts = task_path.split(".")
            if len(parts) < 2:
                # bare task name — unlikely but handle gracefully
                py_name = to_snake_case(parts[0])
                imp_line = f"import {py_name}"
            else:
                # e.g. mathlib.arithmetic.Add → from mathlib.arithmetic import add
                module = ".".join(parts[:-1])
                task_name = to_snake_case(parts[-1])
                imp_line = f"from {module} import {task_name}"
            if imp_line not in self._user_imports:
                self._user_imports.append(imp_line)

    def _convert_task(self, stmt: TaskStatement, indent: int) -> str:
        """Convert task statement to Python def."""
        prefix = INDENT * indent
        py_name = self._task_name(stmt.name)
        if py_name == "main":
            self._has_main = True
        # Build parameter list with optional type hints
        param_parts = []
        for param_name, param_type in stmt.parameters:
            if param_type:
                py_type = self._plain_type_to_python(param_type)
                param_parts.append(f"{self._name(param_name)}: {py_type}")
            else:
                param_parts.append(self._name(param_name))
        params = ", ".join(param_parts)
        header = f"{prefix}def {py_name}({params}):"
        local, assigned = self._task_variables(stmt)
        self._enclosing_locals.append(local)
        try:
            body_lines = self._convert_block(stmt.body, indent + 1)
        finally:
            self._enclosing_locals.pop()
        if not body_lines:
            body_lines = f"{INDENT * (indent + 1)}pass"
        # Python needs a `global` (or, for a task inside a task, `nonlocal`)
        # line before a function may rebind an outer variable; PLAIN does not.
        outer = set().union(*self._enclosing_locals) if self._enclosing_locals else set()
        declarations = (
            ("nonlocal", [n for n in assigned if n not in local and n in outer]),
            ("global", [n for n in assigned
                        if n not in local and n not in outer and n in self._globals]),
        )
        for keyword_, names in reversed(declarations):
            if names:
                joined = ", ".join(self._name(n) for n in names)
                body_lines = f"{INDENT * (indent + 1)}{keyword_} {joined}\n{body_lines}"
        return f"{header}\n{body_lines}"

    def _task_variables(self, task: TaskStatement) -> tuple[set[str], list[str]]:
        """(names the task declares itself, names it assigns to), not
        counting what tasks defined inside it declare or assign."""
        local = {name for name, _ in task.parameters}
        assigned: list[str] = []

        def note(target) -> None:
            if isinstance(target, Identifier) and target.value not in assigned:
                assigned.append(target.value)

        def walk(node) -> None:
            if isinstance(node, TaskStatement):
                return
            if isinstance(node, (VarStatement, FxdStatement)):
                local.add(node.name)
            elif isinstance(node, LoopStatement) and node.variable:
                local.add(node.variable)
            elif isinstance(node, HandleClause) and node.error_name:
                local.add(node.error_name)
            elif isinstance(node, AssignStatement):
                note(node.name)
            elif isinstance(node, SwapStatement):
                note(node.left)
                note(node.right)
            if isinstance(node, Node):
                for value in vars(node).values():
                    walk(value)
            elif isinstance(node, (list, tuple)):
                for item in node:
                    walk(item)

        walk(task.body)
        return local, assigned

    def _convert_var(self, stmt: VarStatement, prefix: str) -> str:
        """Convert var statement to Python assignment with optional type hint."""
        name = self._name(stmt.name)
        if stmt.type_name:
            py_type = self._plain_type_to_python(stmt.type_name)
            if stmt.value is not None:
                val = self._convert_expr(stmt.value)
                return f"{prefix}{name}: {py_type} = {val}"
            return f"{prefix}{name}: {py_type}"
        if stmt.value is not None:
            val = self._convert_expr(stmt.value)
            return f"{prefix}{name} = {val}"
        # var without value - initialize to None
        return f"{prefix}{name} = None"

    def _convert_fxd(self, stmt: FxdStatement, prefix: str) -> str:
        """Convert fxd (constant) to Python Final assignment."""
        # Python convention: UPPER_CASE constants
        name = self._constants.get(stmt.name) or safe_name(stmt.name.upper())
        if stmt.type_name:
            py_type = self._plain_type_to_python(stmt.type_name)
            self._typing_imports.add("Final")
            if stmt.value is not None:
                val = self._convert_expr(stmt.value)
                return f"{prefix}{name}: Final[{py_type}] = {val}"
            return f"{prefix}{name}: Final[{py_type}]"
        if stmt.value is not None:
            val = self._convert_expr(stmt.value)
            return f"{prefix}{name} = {val}  # constant"
        return f"{prefix}{name} = None  # constant"

    def _convert_assign(self, stmt: AssignStatement, prefix: str) -> str:
        """Convert assignment statement."""
        target = self._convert_expr(stmt.name)
        # Compound assignment: emit x += val instead of x = x + val
        if stmt.compound_op:
            # The value was desugared to InfixExpression(target, op, rhs) by the parser.
            # Extract the rhs operand for a clean compound assignment.
            if isinstance(stmt.value, InfixExpression) and stmt.value.right is not None:
                rhs_expr = stmt.value.right
            else:
                rhs_expr = stmt.value
            if stmt.compound_op == "&":
                # s &= x  ->  s += str(x)   (& always produces text)
                return f"{prefix}{target} += {self._concat_operand(rhs_expr, 0, False)}"
            rhs = self._convert_expr(rhs_expr)
            return f"{prefix}{target} {stmt.compound_op}= {rhs}"
        val = self._convert_expr(stmt.value)
        return f"{prefix}{target} = {val}"

    def _convert_deliver(self, stmt: DeliverStatement, prefix: str) -> str:
        """Convert deliver to return."""
        if stmt.return_value is not None:
            val = self._convert_expr(stmt.return_value)
            return f"{prefix}return {val}"
        return f"{prefix}return"

    def _convert_abort(self, stmt: AbortStatement, prefix: str) -> str:
        """Convert abort to raise."""
        if stmt.message is not None:
            msg = self._convert_expr(stmt.message)
            return f"{prefix}raise Exception({msg})"
        return f"{prefix}raise Exception()"

    def _convert_swap(self, stmt: SwapStatement, prefix: str) -> str:
        """Convert swap to Python tuple swap."""
        left = self._convert_expr(stmt.left)
        right = self._convert_expr(stmt.right)
        return f"{prefix}{left}, {right} = {right}, {left}"

    def _convert_if(self, stmt: IfStatement, indent: int) -> str:
        """Convert if/else to Python if/elif/else."""
        prefix = INDENT * indent
        cond = self._convert_expr(stmt.condition)
        lines = [f"{prefix}if {cond}:"]
        body = self._convert_block(stmt.consequence, indent + 1)
        lines.append(body if body else f"{INDENT * (indent + 1)}pass")

        if stmt.alternative is not None:
            # Check if it's an elif (nested if in the alternative block)
            alt_stmts = stmt.alternative.statements
            if (len(alt_stmts) == 1 and isinstance(alt_stmts[0], IfStatement)):
                # Convert to elif
                elif_stmt = alt_stmts[0]
                elif_cond = self._convert_expr(elif_stmt.condition)
                lines.append(f"{prefix}elif {elif_cond}:")
                elif_body = self._convert_block(elif_stmt.consequence, indent + 1)
                lines.append(elif_body if elif_body else f"{INDENT * (indent + 1)}pass")
                if elif_stmt.alternative is not None:
                    # Recursively handle more elif/else
                    rest = self._convert_else_chain(elif_stmt.alternative, indent)
                    lines.append(rest)
            else:
                lines.append(f"{prefix}else:")
                alt_body = self._convert_block(stmt.alternative, indent + 1)
                lines.append(alt_body if alt_body else f"{INDENT * (indent + 1)}pass")

        return "\n".join(lines)

    def _convert_else_chain(self, block: BlockStatement, indent: int) -> str:
        """Recursively convert else/elif chains."""
        prefix = INDENT * indent
        stmts = block.statements
        if len(stmts) == 1 and isinstance(stmts[0], IfStatement):
            elif_stmt = stmts[0]
            cond = self._convert_expr(elif_stmt.condition)
            lines = [f"{prefix}elif {cond}:"]
            body = self._convert_block(elif_stmt.consequence, indent + 1)
            lines.append(body if body else f"{INDENT * (indent + 1)}pass")
            if elif_stmt.alternative is not None:
                lines.append(self._convert_else_chain(elif_stmt.alternative, indent))
            return "\n".join(lines)
        else:
            lines = [f"{prefix}else:"]
            body = self._convert_block(block, indent + 1)
            lines.append(body if body else f"{INDENT * (indent + 1)}pass")
            return "\n".join(lines)


    def _convert_choose(self, stmt: ChooseStatement, indent: int) -> str:
        """Convert choose/choice/default to Python if/elif/else."""
        prefix = INDENT * indent
        lines: list[str] = []

        # Special case: "choose true" uses choices as direct conditions
        is_choose_true = (
            isinstance(stmt.value, BooleanLiteral) and stmt.value.value is True
        ) or (
            isinstance(stmt.value, Identifier) and stmt.value.value == "true"
        )

        for i, choice in enumerate(stmt.choices):
            keyword = "if" if i == 0 else "elif"
            choice_val = self._convert_expr(choice.value)
            if is_choose_true:
                # choose true: each choice is a direct condition
                lines.append(f"{prefix}{keyword} {choice_val}:")
            else:
                val_expr = self._convert_expr(stmt.value)
                lines.append(f"{prefix}{keyword} {val_expr} == {choice_val}:")
            body = self._convert_block(choice.body, indent + 1)
            lines.append(body if body else f"{INDENT * (indent + 1)}pass")

        if stmt.default is not None:
            lines.append(f"{prefix}else:")
            body = self._convert_block(stmt.default, indent + 1)
            lines.append(body if body else f"{INDENT * (indent + 1)}pass")

        return "\n".join(lines)

    def _convert_loop(self, stmt: LoopStatement, indent: int) -> str:
        """Convert loop statement to Python for/while."""
        prefix = INDENT * indent
        lines: list[str] = []

        if stmt.iterable is not None and stmt.variable:
            # Iteration: loop item in collection -> for item in collection:
            var = self._name(stmt.variable)
            iterable = self._convert_expr(stmt.iterable)
            lines.append(f"{prefix}for {var} in {iterable}:")
        elif stmt.start is not None and stmt.end is not None and stmt.variable:
            # Counting: loop i from a to b [step s]
            # PLAIN ranges are inclusive, Python range is exclusive
            var = self._name(stmt.variable)
            start = self._convert_expr(stmt.start)
            end = self._range_end(stmt.end, 1)
            if stmt.step is not None:
                step = self._convert_expr(stmt.step)
                if self._is_negative_literal(stmt.step):
                    # Counting down: the end value is still included
                    end = self._range_end(stmt.end, -1)
                lines.append(f"{prefix}for {var} in range({start}, {end}, {step}):")
            else:
                lines.append(f"{prefix}for {var} in range({start}, {end}):")
        elif stmt.condition is not None:
            # While-style: loop condition -> while condition:
            cond = self._convert_expr(stmt.condition)
            lines.append(f"{prefix}while {cond}:")
        else:
            # Infinite loop fallback
            lines.append(f"{prefix}while True:")

        body = self._convert_block(stmt.body, indent + 1)
        lines.append(body if body else f"{INDENT * (indent + 1)}pass")
        return "\n".join(lines)

    @staticmethod
    def _is_negative_literal(expr: Expression | None) -> bool:
        return (isinstance(expr, PrefixExpression) and expr.operator == "-"
                and isinstance(expr.right, (IntegerLiteral, FloatLiteral)))

    def _range_end(self, end: Expression, offset: int) -> str:
        """PLAIN ranges include the end value; Python's range() does not."""
        text = self._wrap(end, _PY_PREC["+"])
        return f"{text} + 1" if offset > 0 else f"{text} - 1"

    def _convert_attempt(self, stmt: AttemptStatement, indent: int) -> str:
        """Convert attempt/handle/ensure to try/except/finally."""
        prefix = INDENT * indent
        lines = [f"{prefix}try:"]
        body = self._convert_block(stmt.body, indent + 1)
        lines.append(body if body else f"{INDENT * (indent + 1)}pass")

        inner = INDENT * (indent + 1)
        if any(h.pattern is not None for h in stmt.handlers):
            # Pattern handlers: the first clause whose text appears in the
            # error message runs; a clause without a pattern always matches.
            self._err_counter += 1
            exc = "_err" if self._err_counter == 1 else f"_err{self._err_counter}"
            lines.append(f"{prefix}except Exception as {exc}:")
            has_catch_all = False
            for i, handler in enumerate(stmt.handlers):
                if handler.pattern is not None:
                    kw = "if" if i == 0 else "elif"
                    pat = self._concat_operand(handler.pattern, _PY_PREC["=="], False)
                    lines.append(f"{inner}{kw} {pat} in str({exc}):")
                else:
                    has_catch_all = True
                    lines.append(f"{inner}else:" if i > 0 else f"{inner}if True:")
                body_lines = []
                if handler.error_name:
                    body_lines.append(
                        f"{INDENT * (indent + 2)}{self._name(handler.error_name)} = str({exc})")
                hbody = self._convert_block(handler.body, indent + 2)
                if hbody:
                    body_lines.append(hbody)
                lines.append("\n".join(body_lines) if body_lines
                             else f"{INDENT * (indent + 2)}pass")
                if handler.pattern is None:
                    break  # later clauses can never run
            if not has_catch_all:
                lines.append(f"{inner}else:")
                lines.append(f"{INDENT * (indent + 2)}raise")
        else:
            for handler in stmt.handlers[:1]:
                # Without patterns only the first clause can ever run
                if handler.error_name:
                    name = self._name(handler.error_name)
                    lines.append(f"{prefix}except Exception as {name}:")
                    # PLAIN binds the error *message* (a string)
                    lines.append(f"{inner}{name} = str({name})")
                else:
                    lines.append(f"{prefix}except Exception:")
                hbody = self._convert_block(handler.body, indent + 1)
                if hbody:
                    lines.append(hbody)
                elif not handler.error_name:
                    lines.append(f"{inner}pass")

        if stmt.ensure is not None:
            lines.append(f"{prefix}finally:")
            ebody = self._convert_block(stmt.ensure, indent + 1)
            lines.append(ebody if ebody else f"{INDENT * (indent + 1)}pass")

        return "\n".join(lines)

    def _convert_record(self, stmt: RecordStatement, indent: int) -> str:
        """Convert record to Python dataclass."""
        prefix = INDENT * indent
        self._imports.add("dataclasses")
        lines = [f"{prefix}@dataclasses.dataclass"]

        # Handle inheritance (record names stay PascalCase — they're class names)
        if stmt.with_records:
            self.result.add_warning(
                WarningCategory.MANUAL_FIX_NEEDED,
                f"Record '{stmt.name}' composes {', '.join(stmt.with_records)} "
                f"using 'with'; converted as inheritance",
                suggestion="Check the field order of the generated dataclass",
            )
        parents = stmt.based_on + stmt.with_records
        if parents:
            bases = ", ".join(parents)
            lines.append(f"{prefix}class {stmt.name}({bases}):")
        else:
            lines.append(f"{prefix}class {stmt.name}:")

        if not stmt.fields:
            lines.append(f"{INDENT * (indent + 1)}pass")
        else:
            for fld in stmt.fields:
                py_type = self._plain_type_to_python(fld.type_name) if fld.type_name else "any"
                if fld.default_value is not None:
                    default = self._convert_expr(fld.default_value)
                    if isinstance(fld.default_value, (ListLiteral, TableLiteral)):
                        # dataclasses reject mutable defaults
                        default = f"dataclasses.field(default_factory=lambda: {default})"
                    lines.append(f"{INDENT * (indent + 1)}{safe_name(fld.name)}: {py_type} = {default}")
                else:
                    lines.append(f"{INDENT * (indent + 1)}{safe_name(fld.name)}: {py_type}")

        return "\n".join(lines)

    def _convert_block(self, block: BlockStatement | None, indent: int) -> str:
        """Convert a block of statements to Python code."""
        if block is None or not block.statements:
            return ""
        converted: list[str] = []
        for stmt in block.statements:
            line = self._convert_statement(stmt, indent)
            if line:
                converted.append(line)
        return "\n".join(converted)

    # ---- Expression Conversion ----

    def _convert_expr(self, expr: Expression | None) -> str:
        """Convert a PLAIN expression to Python."""
        if expr is None:
            return ""

        if isinstance(expr, Identifier):
            return self._convert_identifier(expr)
        if isinstance(expr, IntegerLiteral):
            return str(expr.value)
        if isinstance(expr, FloatLiteral):
            return str(expr.value)
        if isinstance(expr, StringLiteral):
            return self._convert_string(expr)
        if isinstance(expr, InterpolatedString):
            return self._convert_interpolated_string(expr)
        if isinstance(expr, BooleanLiteral):
            return "True" if expr.value else "False"
        if isinstance(expr, NullLiteral):
            return "None"
        if isinstance(expr, ListLiteral):
            elements = ", ".join(self._convert_expr(e) for e in expr.elements)
            return f"[{elements}]"
        if isinstance(expr, TableLiteral):
            pairs = ", ".join(
                f"{self._convert_expr(k)}: {self._convert_expr(v)}"
                for k, v in expr.pairs
            )
            return "{" + pairs + "}"
        if isinstance(expr, PrefixExpression):
            return self._convert_prefix(expr)
        if isinstance(expr, InfixExpression):
            return self._convert_infix(expr)
        if isinstance(expr, CallExpression):
            return self._convert_call(expr)
        if isinstance(expr, IndexExpression):
            left = self._wrap(expr.left, _ATOM_PREC)
            idx = self._convert_expr(expr.index)
            return f"{left}[{idx}]"
        if isinstance(expr, DotExpression):
            left = self._wrap(expr.left, _ATOM_PREC)
            if (isinstance(expr.left, Identifier)
                    and expr.left.value in self._table_names):
                # table.key is shorthand for table["key"]
                return f"{left}[{self._convert_string(StringLiteral(expr.right))}]"
            return f"{left}.{safe_name(expr.right)}"
        if isinstance(expr, RecordLiteral):
            type_name = self._convert_expr(expr.type_name)
            fields = ", ".join(
                f"{safe_name(name)}={self._convert_expr(value)}"
                for name, value in expr.fields
            )
            return f"{type_name}({fields})"

        self.result.add_warning(
            WarningCategory.UNSUPPORTED_FEATURE,
            f"Unknown expression type: {type(expr).__name__}"
        )
        return str(expr)

    def _name(self, name: str) -> str:
        """Python spelling of a PLAIN variable name."""
        if name in self._constants:
            return self._constants[name]
        return safe_name(name)

    def _task_name(self, name: str) -> str:
        """Python spelling of a PLAIN task name."""
        return safe_name(plain_task_to_python_func(name))

    def _convert_identifier(self, expr: Identifier) -> str:
        """Convert PLAIN identifier to Python."""
        name = expr.value
        # Map PLAIN boolean/null literals that might be identifiers
        if name == "true":
            return "True"
        if name == "false":
            return "False"
        if name == "null":
            return "None"
        if name in self._known_tasks and name not in self._value_names:
            # A task passed as a value, e.g. create_timer(500, OnTick)
            return self._task_name(name)
        return self._name(name)

    @staticmethod
    def _escape(value: str, quote: str = '"') -> str:
        """Escape text for use inside a Python string literal."""
        out = []
        for ch in value:
            if ch == "\\":
                out.append("\\\\")
            elif ch == quote:
                out.append("\\" + quote)
            elif ch == "\n":
                out.append("\\n")
            elif ch == "\t":
                out.append("\\t")
            elif ch == "\r":
                out.append("\\r")
            elif ord(ch) < 32:
                out.append(f"\\x{ord(ch):02x}")
            else:
                out.append(ch)
        return "".join(out)

    def _convert_string(self, expr: StringLiteral) -> str:
        """Convert a PLAIN string literal to Python string."""
        # The lexer has already decoded escape sequences, so re-escape here.
        # Inside an f-string use the other quote so it also works before 3.12.
        quote = "'" if self._fstring_depth else '"'
        return f"{quote}{self._escape(expr.value, quote)}{quote}"

    def _convert_interpolated_string(self, expr: InterpolatedString) -> str:
        """Convert v-string to Python f-string.

        v"Hello {name}" -> f"Hello {name}". Each {...} holds a PLAIN
        expression, which is converted like any other expression.
        """
        value = expr.value
        parts: list[str] = []
        text_start = 0
        i = 0
        n = len(value)

        def add_text(text: str) -> None:
            parts.append(self._escape(text).replace("{", "{{").replace("}", "}}"))

        while i < n:
            if value[i] != "{":
                i += 1
                continue
            # Find the matching close brace
            depth = 0
            end = -1
            for j in range(i, n):
                if value[j] == "{":
                    depth += 1
                elif value[j] == "}":
                    depth -= 1
                    if depth == 0:
                        end = j
                        break
            if end < 0:
                break  # no closing brace: the rest is literal text
            converted = self._convert_embedded_expr(value[i + 1:end])
            if converted is None:
                i = end + 1  # not an expression: leave it as literal text
                continue
            add_text(value[text_start:i])
            parts.append("{" + converted + "}")
            i = text_start = end + 1
        add_text(value[text_start:])
        return 'f"' + "".join(parts) + '"'

    def _convert_embedded_expr(self, source: str) -> str | None:
        """Convert the PLAIN expression inside a v-string's {...}."""
        if not source.strip():
            return None
        parser = Parser(source)
        expr = parser.parse_expression(Precedence.LOWEST.value)
        parser.skip_newlines()
        if parser.errors or parser.cur.type != TokenType.EOF:
            return None
        self._fstring_depth += 1
        try:
            text = self._convert_expr(expr)
        finally:
            self._fstring_depth -= 1
        if not self._prints_alike(expr):
            # Python would write True, 85.0 or ['a'] where PLAIN writes
            # true, 85 and [a]
            return f"{self._runtime('plain_str')}({text})"
        if isinstance(expr, (TableLiteral,)) or text.startswith("{"):
            text = f"({text})"
        return text

    # ---- Operators ----

    def _prec(self, expr: Expression | None) -> int:
        """Python binding strength of the code an expression converts to."""
        if isinstance(expr, InfixExpression):
            op = _OP_MAP.get(expr.operator, expr.operator)
            return _PY_PREC.get(op, 0)
        if isinstance(expr, PrefixExpression):
            return _PY_PREC["not"] if expr.operator == "not" else _PY_PREC["neg"]
        if isinstance(expr, CallExpression) and isinstance(expr.function, Identifier):
            # Some stdlib calls expand to an operator expression
            mapping = self._stdlib_flat.get(expr.function.value)
            if mapping and mapping.get("call_style") == "special":
                template = mapping.get("python_template") or ""
                if " ** " in template:
                    return _PY_PREC["**"]
                if " in " in template or " is " in template:
                    return _PY_PREC["=="]
                if template.startswith("{0} ") and template.endswith("}"):
                    return _PY_PREC.get(template.split()[1], 0)
        return _ATOM_PREC

    def _wrap(self, expr: Expression | None, min_prec: int,
              strict: bool = False) -> str:
        """Convert expr, adding parentheses if it binds more loosely than
        min_prec (or equally loosely, when strict)."""
        text = self._convert_expr(expr)
        prec = self._prec(expr)
        if prec < min_prec or (strict and prec == min_prec):
            return f"({text})"
        return text

    def _is_text(self, expr: Expression | None) -> bool:
        """True if the expression certainly produces a string."""
        if isinstance(expr, (StringLiteral, InterpolatedString)):
            return True
        if isinstance(expr, Identifier):
            return expr.value in self._text_names
        if isinstance(expr, InfixExpression) and expr.operator == "&":
            return True
        if isinstance(expr, InfixExpression) and expr.operator == "+":
            return self._is_text(expr.left) and self._is_text(expr.right)
        if isinstance(expr, CallExpression) and isinstance(expr.function, Identifier):
            return expr.function.value in (
                "to_string", "upper", "lower", "trim", "join", "substring",
                "replace", "chr", "to_bin", "to_hex", "from_hex", "from_bin", "get",
                "read_file",
            )
        return False

    def _is_whole_number(self, expr: Expression | None) -> bool:
        """True if the expression certainly produces an integer."""
        if isinstance(expr, IntegerLiteral):
            return True
        if isinstance(expr, Identifier):
            return expr.value in self._int_names
        if isinstance(expr, PrefixExpression) and expr.operator == "-":
            return self._is_whole_number(expr.right)
        if isinstance(expr, InfixExpression) and expr.operator in ("+", "-", "*", "//", "%"):
            return (self._is_whole_number(expr.left)
                    and self._is_whole_number(expr.right))
        if isinstance(expr, CallExpression) and isinstance(expr.function, Identifier):
            return (expr.function.value in ("len", "to_int", "random_int")
                    and expr.function.value not in self._known_tasks)
        return False

    def _prints_alike(self, expr: Expression | None) -> bool:
        """True if Python's own text form of the value is certain to be the
        same as PLAIN's: text and whole numbers. Anything else might be a
        boolean, float, list, table or null, which the two write differently."""
        return self._is_text(expr) or self._is_whole_number(expr)

    def _concat_operand(self, expr: Expression | None, min_prec: int,
                        strict: bool) -> str:
        """Convert one side of `&`. PLAIN's & turns any value into text;
        Python's + does not, so non-text operands are converted, using
        PLAIN's text form of the value."""
        if self._is_text(expr):
            return self._wrap(expr, min_prec, strict)
        if self._is_whole_number(expr):
            return f"str({self._convert_expr(expr)})"
        return f"{self._runtime('plain_str')}({self._convert_expr(expr)})"

    def _runtime(self, helper: str) -> str:
        """Note that a plain_runtime helper is used; returns its name."""
        self._runtime_used.add(helper)
        return helper

    def _convert_prefix(self, expr: PrefixExpression) -> str:
        """Convert prefix expression to Python."""
        op = expr.operator
        if op == "not":
            return f"not {self._wrap(expr.right, _PY_PREC['not'])}"
        right = self._wrap(expr.right, _PY_PREC["neg"])
        if op == "-" and right.startswith("-"):
            right = f"({right})"
        return f"{op}{right}"

    def _convert_infix(self, expr: InfixExpression) -> str:
        """Convert infix expression to Python."""
        op = expr.operator
        py_op = _OP_MAP.get(op, op)
        prec = _PY_PREC.get(py_op, 0)

        # Parentheses are not kept in the syntax tree, so put them back
        # wherever Python would otherwise group things differently.
        if py_op == "**":
            left_strict, right_strict = True, False      # right-associative
        elif prec == _PY_PREC["=="]:
            left_strict, right_strict = True, True       # Python chains a < b < c
        else:
            left_strict, right_strict = False, True      # left-associative

        if op == "&":
            left = self._concat_operand(expr.left, prec, left_strict)
            right = self._concat_operand(expr.right, prec, right_strict)
        else:
            left = self._wrap(expr.left, prec, left_strict)
            right = self._wrap(expr.right, prec, right_strict)
        return f"{left} {py_op} {right}"

    def _convert_call(self, expr: CallExpression) -> str:
        """Convert a PLAIN function call to Python, applying stdlib mapping."""
        # Get function name
        func_name = ""
        if isinstance(expr.function, Identifier):
            func_name = expr.function.value
        elif isinstance(expr.function, DotExpression):
            # method call: obj.method(args)
            left = self._wrap(expr.function.left, _ATOM_PREC)
            method = safe_name(expr.function.right)
            # If calling on a known module, convert task name to snake_case
            if isinstance(expr.function.left, Identifier) and expr.function.left.value in self._user_modules:
                method = to_snake_case(method)
            args = ", ".join(self._convert_expr(a) for a in expr.arguments)
            return f"{left}.{method}({args})"
        else:
            # dynamic call
            fn = self._wrap(expr.function, _ATOM_PREC)
            args = ", ".join(self._convert_expr(a) for a in expr.arguments)
            return f"{fn}({args})"

        # Check stdlib mapping
        if func_name in self._stdlib_flat:
            mapping = self._stdlib_flat[func_name]
            call_style = mapping.get("call_style", "function")
            import_req = mapping.get("import_required")
            if import_req:
                self._imports.add(import_req)

            converted_args = [self._convert_expr(a) for a in expr.arguments]

            if (func_name == "remove" and len(expr.arguments) == 2
                    and isinstance(expr.arguments[0], Identifier)
                    and expr.arguments[0].value in self._table_names):
                # A Python dict has no .remove(); the helper takes either
                return f"{self._runtime('plain_remove')}({', '.join(converted_args)})"

            if call_style == "runtime":
                # Copied into the output from stdlib_mapping/plain_runtime.py
                return f"{self._runtime(mapping['python_name'])}({', '.join(converted_args)})"

            if call_style == "function":
                py_name = mapping["python_name"]
                if func_name == "to_string":
                    py_name = self._runtime("plain_str")
                elif func_name == "display" and not all(
                        self._prints_alike(a) for a in expr.arguments):
                    # print() would write True, 85.0 or ['a'] where PLAIN
                    # writes true, 85 and [a]
                    py_name = self._runtime("plain_display")
                args_str = ", ".join(converted_args)
                return f"{py_name}({args_str})"

            elif call_style == "special":
                template = mapping.get("python_template", "")
                if template and converted_args:
                    # Arguments are spliced into an expression, so protect
                    # any that are themselves operator expressions.
                    safe_args = [self._wrap(a, _ATOM_PREC) for a in expr.arguments]
                    try:
                        return template.format(*safe_args)
                    except IndexError:
                        pass  # wrong number of arguments: fall through
                elif mapping.get("python_name"):
                    if not converted_args and "(" in mapping["python_name"]:
                        # The mapping is already a complete expression
                        return mapping["python_name"]
                    args_str = ", ".join(converted_args)
                    return f"{mapping['python_name']}({args_str})"
                return f"{func_name}({', '.join(converted_args)})"

            elif call_style == "method_from_function":
                arg_transform = mapping.get("arg_transform", "")
                py_method = mapping["python_name"]
                if arg_transform == "first_arg_becomes_object" and converted_args:
                    obj = self._wrap(expr.arguments[0], _ATOM_PREC)
                    rest = ", ".join(converted_args[1:])
                    return f"{obj}.{py_method}({rest})"
                elif arg_transform == "swap_and_first_becomes_object" and len(converted_args) >= 2:
                    # join(lst, sep) -> sep.join(lst)
                    obj = self._wrap(expr.arguments[1], _ATOM_PREC)
                    rest = converted_args[0]
                    return f"{obj}.{py_method}({rest})"
                else:
                    args_str = ", ".join(converted_args)
                    return f"{py_method}({args_str})"

        # Not a stdlib function - convert as regular call
        # Convert PascalCase task names to snake_case function names
        if (func_name not in self._known_tasks and func_name[:1].islower()
                and func_name not in self._warned_calls
                and "_" + func_name not in self._warned_calls):
            # Lower-case names that are not tasks in this file are PLAIN
            # built-ins; this one has no entry in the stdlib mapping.
            self._warned_calls.add(func_name)
            self.result.add_warning(
                WarningCategory.MANUAL_FIX_NEEDED,
                f"'{func_name}()' has no Python equivalent in the converter's "
                f"stdlib mapping; the call was copied as-is",
                suggestion=f"Define or import a Python '{func_name}' function",
            )
        call_name = self._task_name(func_name)
        args = ", ".join(self._convert_expr(a) for a in expr.arguments)
        return f"{call_name}({args})"
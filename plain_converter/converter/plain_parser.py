"""
PLAIN language parser for the converter.

Provides a tokenizer, AST node classes, and a recursive descent parser
for PLAIN source code. This is a Python reimplementation tailored for
the converter (not the full interpreter).
"""

from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any
import re


# ============================================================================
# TOKEN TYPES
# ============================================================================

class TokenType(Enum):
    """Token types for the PLAIN lexer."""
    # Special
    ILLEGAL = auto()
    EOF = auto()
    NEWLINE = auto()
    INDENT = auto()
    DEDENT = auto()

    # Literals
    IDENT = auto()
    INT = auto()
    FLOAT = auto()
    STRING = auto()
    VSTRING = auto()

    # Keywords - Task
    TASK = auto()
    WITH = auto()
    USING = auto()
    DELIVER = auto()
    ABORT = auto()
    SWAP = auto()

    # Keywords - Variables
    VAR = auto()
    FXD = auto()
    AS = auto()

    # Keywords - Control flow
    IF = auto()
    THEN = auto()
    ELSE = auto()
    CHOOSE = auto()
    CHOICE = auto()
    DEFAULT = auto()
    LOOP = auto()
    FROM = auto()
    TO = auto()
    STEP = auto()
    IN = auto()
    EXIT = auto()
    CONTINUE = auto()

    # Keywords - Error handling
    ATTEMPT = auto()
    HANDLE = auto()
    ENSURE = auto()

    # Keywords - Records
    RECORD = auto()
    BASED = auto()
    ON = auto()

    # Keywords - Types
    INTEGER = auto()
    FLOAT_TYPE = auto()
    STRING_TYPE = auto()
    BOOLEAN = auto()
    LIST = auto()
    TABLE = auto()
    OF = auto()

    # Keywords - Literals
    TRUE = auto()
    FALSE = auto()
    NULL = auto()

    # Keywords - Logical
    AND = auto()
    OR = auto()
    NOT = auto()

    # Keywords - Comments
    REM = auto()
    NOTE = auto()

    # Keywords - Modules
    USE = auto()
    ASSEMBLIES = auto()
    MODULES = auto()
    TASKS = auto()

    # Operators
    PLUS = auto()
    MINUS = auto()
    ASTERISK = auto()
    SLASH = auto()
    MODULO = auto()
    POWER = auto()      # **
    INTDIV = auto()     # //
    AMPERSAND = auto()  # string concat

    # Comparison
    EQ = auto()       # ==
    NOT_EQ = auto()   # !=
    LT = auto()       # <
    GT = auto()       # >
    LT_EQ = auto()    # <=
    GT_EQ = auto()    # >=

    # Assignment
    ASSIGN = auto()   # =
    PLUS_ASSIGN = auto()    # +=
    MINUS_ASSIGN = auto()   # -=
    STAR_ASSIGN = auto()    # *=
    SLASH_ASSIGN = auto()   # /=
    MOD_ASSIGN = auto()     # %=
    CONCAT_ASSIGN = auto()  # &=

    # Delimiters
    LPAREN = auto()   # (
    RPAREN = auto()   # )
    LBRACKET = auto() # [
    RBRACKET = auto() # ]
    LBRACE = auto()   # {
    RBRACE = auto()   # }
    COMMA = auto()    # ,
    DOT = auto()      # .
    COLON = auto()    # :


# Keyword map
KEYWORDS = {
    "task": TokenType.TASK, "with": TokenType.WITH, "using": TokenType.USING,
    "deliver": TokenType.DELIVER, "abort": TokenType.ABORT, "swap": TokenType.SWAP,
    "var": TokenType.VAR, "fxd": TokenType.FXD, "as": TokenType.AS,
    "if": TokenType.IF, "then": TokenType.THEN, "else": TokenType.ELSE,
    "choose": TokenType.CHOOSE, "choice": TokenType.CHOICE,
    "default": TokenType.DEFAULT,
    "loop": TokenType.LOOP, "from": TokenType.FROM, "to": TokenType.TO,
    "step": TokenType.STEP, "in": TokenType.IN,
    "exit": TokenType.EXIT, "continue": TokenType.CONTINUE,
    "attempt": TokenType.ATTEMPT, "handle": TokenType.HANDLE,
    "ensure": TokenType.ENSURE,
    "record": TokenType.RECORD, "based": TokenType.BASED, "on": TokenType.ON,
    "integer": TokenType.INTEGER, "int": TokenType.INTEGER,
    "float": TokenType.FLOAT_TYPE, "flt": TokenType.FLOAT_TYPE,
    "string": TokenType.STRING_TYPE, "str": TokenType.STRING_TYPE,
    "boolean": TokenType.BOOLEAN, "bln": TokenType.BOOLEAN,
    "list": TokenType.LIST, "lst": TokenType.LIST,
    "table": TokenType.TABLE, "tbl": TokenType.TABLE, "of": TokenType.OF,
    "true": TokenType.TRUE, "false": TokenType.FALSE, "null": TokenType.NULL,
    "and": TokenType.AND, "or": TokenType.OR, "not": TokenType.NOT,
}


# ============================================================================
# TOKEN
# ============================================================================

@dataclass
class Token:
    """A single token from the PLAIN lexer."""
    type: TokenType
    literal: str
    line: int = 0
    column: int = 0


# ============================================================================
# AST NODES
# ============================================================================

@dataclass
class Node:
    """Base AST node."""
    pass

@dataclass
class Expression(Node):
    """Base class for expression nodes."""
    pass

@dataclass
class Statement(Node):
    """Base class for statement nodes."""
    pass

@dataclass
class Program(Node):
    """Root AST node containing all statements."""
    statements: list[Statement] = field(default_factory=list)

# --- Expressions ---

@dataclass
class Identifier(Expression):
    value: str

@dataclass
class IntegerLiteral(Expression):
    value: int

@dataclass
class FloatLiteral(Expression):
    value: float

@dataclass
class StringLiteral(Expression):
    value: str

@dataclass
class InterpolatedString(Expression):
    value: str  # raw content with {expressions}

@dataclass
class BooleanLiteral(Expression):
    value: bool

@dataclass
class NullLiteral(Expression):
    pass

@dataclass
class ListLiteral(Expression):
    elements: list[Expression] = field(default_factory=list)

@dataclass
class TableLiteral(Expression):
    pairs: list[tuple[Expression, Expression]] = field(default_factory=list)

@dataclass
class PrefixExpression(Expression):
    operator: str
    right: Expression | None = None

@dataclass
class InfixExpression(Expression):
    left: Expression | None = None
    operator: str = ""
    right: Expression | None = None

@dataclass
class CallExpression(Expression):
    function: Expression | None = None
    arguments: list[Expression] = field(default_factory=list)

@dataclass
class IndexExpression(Expression):
    left: Expression | None = None
    index: Expression | None = None

@dataclass
class DotExpression(Expression):
    left: Expression | None = None
    right: str = ""

@dataclass
class RecordLiteral(Expression):
    """Record construction: TypeName(field: value, ...)"""
    type_name: Expression | None = None
    fields: list[tuple[str, Expression]] = field(default_factory=list)

# --- Statements ---

@dataclass
class VarStatement(Statement):
    name: str = ""
    type_name: str | None = None
    value: Expression | None = None

@dataclass
class FxdStatement(Statement):
    name: str = ""
    type_name: str | None = None
    value: Expression | None = None

@dataclass
class AssignStatement(Statement):
    name: Expression | None = None  # can be identifier or index expr
    value: Expression | None = None
    compound_op: str | None = None  # '+', '-', '*', '/', '%', '&' for compound assignments

@dataclass
class ExpressionStatement(Statement):
    expression: Expression | None = None

@dataclass
class DeliverStatement(Statement):
    return_value: Expression | None = None

@dataclass
class AbortStatement(Statement):
    message: Expression | None = None

@dataclass
class SwapStatement(Statement):
    left: Expression | None = None
    right: Expression | None = None

@dataclass
class ExitStatement(Statement):
    pass

@dataclass
class ContinueStatement(Statement):
    pass

@dataclass
class CommentStatement(Statement):
    text: str = ""
    is_block: bool = False

@dataclass
class BlockStatement(Node):
    statements: list[Statement] = field(default_factory=list)

# --- Control Flow ---

@dataclass
class IfStatement(Statement):
    condition: Expression | None = None
    consequence: BlockStatement | None = None
    alternative: BlockStatement | None = None  # else block or nested if

@dataclass
class ChoiceClause(Node):
    value: Expression | None = None
    body: BlockStatement | None = None

@dataclass
class ChooseStatement(Statement):
    value: Expression | None = None
    choices: list[ChoiceClause] = field(default_factory=list)
    default: BlockStatement | None = None

@dataclass
class LoopStatement(Statement):
    condition: Expression | None = None   # while-style
    variable: str | None = None           # counting/iteration
    start: Expression | None = None       # counting: from
    end: Expression | None = None         # counting: to
    step: Expression | None = None        # counting: step
    iterable: Expression | None = None    # iteration: in
    body: BlockStatement | None = None

# --- Task/Function ---

@dataclass
class TaskStatement(Statement):
    name: str = ""
    parameters: list[tuple[str, str | None]] = field(default_factory=list)
    is_function: bool = False  # True if 'using', False if 'with' or no params
    body: BlockStatement | None = None

# --- Error Handling ---

@dataclass
class HandleClause(Node):
    pattern: Expression | None = None
    error_name: str | None = None
    body: BlockStatement | None = None

@dataclass
class AttemptStatement(Statement):
    body: BlockStatement | None = None
    handlers: list[HandleClause] = field(default_factory=list)
    ensure: BlockStatement | None = None

# --- Records ---

@dataclass
class RecordField(Node):
    name: str = ""
    type_name: str = ""
    default_value: Expression | None = None

@dataclass
class RecordStatement(Statement):
    name: str = ""
    fields: list[RecordField] = field(default_factory=list)
    based_on: list[str] = field(default_factory=list)
    with_records: list[str] = field(default_factory=list)

# --- Imports ---

@dataclass
class UseStatement(Statement):
    """Represents a use: block with assemblies, modules, and tasks sections."""
    assemblies: list[str] = field(default_factory=list)   # e.g. ["mathlib", "textlib"]
    modules: list[str] = field(default_factory=list)      # e.g. ["helpers", "mathlib.geometry"]
    tasks: list[str] = field(default_factory=list)        # e.g. ["mathlib.arithmetic.Add", "helpers.Greet"]


# ============================================================================
# LEXER
# ============================================================================

# Keywords that only count as keywords when written with a trailing colon
# (matches the Go lexer: `tasks` alone is an ordinary identifier).
COLON_KEYWORDS = {
    "use": TokenType.USE, "assemblies": TokenType.ASSEMBLIES,
    "modules": TokenType.MODULES, "tasks": TokenType.TASKS,
}

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "\\": "\\", '"': '"', "'": "'"}

_TWO_CHAR_TOKENS = {
    "==": TokenType.EQ, "!=": TokenType.NOT_EQ,
    "<=": TokenType.LT_EQ, ">=": TokenType.GT_EQ,
    "+=": TokenType.PLUS_ASSIGN, "-=": TokenType.MINUS_ASSIGN,
    "*=": TokenType.STAR_ASSIGN, "/=": TokenType.SLASH_ASSIGN,
    "%=": TokenType.MOD_ASSIGN, "&=": TokenType.CONCAT_ASSIGN,
    "**": TokenType.POWER, "//": TokenType.INTDIV,
}

_ONE_CHAR_TOKENS = {
    "+": TokenType.PLUS, "-": TokenType.MINUS,
    "*": TokenType.ASTERISK, "/": TokenType.SLASH,
    "%": TokenType.MODULO, "&": TokenType.AMPERSAND,
    "<": TokenType.LT, ">": TokenType.GT,
    "=": TokenType.ASSIGN,
    "(": TokenType.LPAREN, ")": TokenType.RPAREN,
    "[": TokenType.LBRACKET, "]": TokenType.RBRACKET,
    "{": TokenType.LBRACE, "}": TokenType.RBRACE,
    ",": TokenType.COMMA, ".": TokenType.DOT,
    ":": TokenType.COLON,
}


def _is_letter(ch: str) -> bool:
    return ("a" <= ch <= "z") or ("A" <= ch <= "Z") or ch == "_"


def _is_digit(ch: str) -> bool:
    return "0" <= ch <= "9"


class Lexer:
    """Tokenizer for PLAIN source code.

    Mirrors internal/lexer/lexer.go, with two deliberate differences that
    suit a converter: comments are kept as REM/NOTE tokens instead of being
    discarded, and NEWLINE/INDENT/DEDENT are suppressed inside (), [] and {}
    so multi-line literals and calls read as one logical line.
    """

    def __init__(self, source: str):
        self.source = source.replace("\r\n", "\n").replace("\r", "\n")
        self.tokens: list[Token] = []
        self.indent_stack: list[int] = [0]
        self._line_indent = 0
        self._depth = 0            # nesting depth of (), [], {}
        self._line_start_idx = 0   # index in self.tokens where this line began
        self._line_hoist_ok = False  # line began outside brackets
        self._tokenize()

    # ---- helpers ----

    def _emit(self, tok_type: TokenType, literal: str, line: int, col: int) -> None:
        self.tokens.append(Token(tok_type, literal, line, col))

    def _emit_indentation(self, indent: int, line_num: int) -> None:
        """Emit INDENT/DEDENT tokens based on indentation change."""
        current = self.indent_stack[-1]
        if indent > current:
            self.indent_stack.append(indent)
            self._emit(TokenType.INDENT, "", line_num, 0)
        elif indent < current:
            while len(self.indent_stack) > 1 and self.indent_stack[-1] > indent:
                self.indent_stack.pop()
                self._emit(TokenType.DEDENT, "", line_num, 0)

    def _end_line(self, line: int) -> None:
        """Emit a NEWLINE at the end of a logical line."""
        if self._depth > 0:
            return
        if self.tokens and self.tokens[-1].type not in (
                TokenType.NEWLINE, TokenType.INDENT, TokenType.DEDENT):
            self._emit(TokenType.NEWLINE, "\\n", line, 0)

    @staticmethod
    def _measure_indent(src: str, i: int) -> tuple[int, int]:
        """Return (indent width, index of first non-blank char) from i."""
        indent = 0
        n = len(src)
        while i < n and src[i] in " \t":
            indent += 4 if src[i] == "\t" else 1
            i += 1
        return indent, i

    # ---- main loop ----

    def _tokenize(self) -> None:
        src = self.source
        n = len(src)
        i = 0
        line = 1
        line_start = 0
        at_line_start = True

        while i < n:
            if at_line_start:
                line_start = i
                indent, j = self._measure_indent(src, i)
                if j >= n:
                    i = j
                    break
                if src[j] == "\n":      # blank line
                    i = j + 1
                    line += 1
                    continue
                i = j
                at_line_start = False
                self._line_hoist_ok = self._depth == 0
                if self._depth == 0:
                    self._emit_indentation(indent, line)
                self._line_start_idx = len(self.tokens)
                self._line_indent = indent
                continue

            ch = src[i]
            col = i - line_start

            if ch == "\n":
                self._end_line(line)
                i += 1
                line += 1
                at_line_start = True
                continue

            if ch in " \t":
                i += 1
                continue

            if ch == '"':
                i, line = self._read_string(i + 1, line, col, TokenType.STRING)
                continue

            if _is_digit(ch):
                i = self._read_number(i, line, col)
                continue

            if _is_letter(ch):
                j = i + 1
                while j < n and (_is_letter(src[j]) or _is_digit(src[j])):
                    j += 1
                literal = src[i:j]
                nxt = src[j] if j < n else ""

                if literal == "v" and nxt == '"':
                    i, line = self._read_string(j + 1, line, col, TokenType.VSTRING)
                    continue

                if nxt == ":":
                    if literal == "rem":
                        i = self._read_rem(j + 1, line, col)
                        continue
                    if literal == "note":
                        i, line, at_line_start = self._read_note(j + 1, line, col)
                        continue
                    if literal in COLON_KEYWORDS:
                        self._emit(COLON_KEYWORDS[literal], literal, line, col)
                        i = j + 1
                        continue

                self._emit(KEYWORDS.get(literal, TokenType.IDENT), literal, line, col)
                i = j
                continue

            two = src[i:i + 2]
            if two in _TWO_CHAR_TOKENS:
                self._emit(_TWO_CHAR_TOKENS[two], two, line, col)
                i += 2
                continue

            if ch in _ONE_CHAR_TOKENS:
                if ch in "([{":
                    self._depth += 1
                elif ch in ")]}" and self._depth > 0:
                    self._depth -= 1
                self._emit(_ONE_CHAR_TOKENS[ch], ch, line, col)
                i += 1
                continue

            self._emit(TokenType.ILLEGAL, ch, line, col)
            i += 1

        # End of input: close the last line and any open blocks
        self._depth = 0
        self._end_line(line)
        while len(self.indent_stack) > 1:
            self.indent_stack.pop()
            self._emit(TokenType.DEDENT, "", line, 0)
        self._emit(TokenType.EOF, "", line, 0)

    # ---- token readers ----

    def _read_string(self, i: int, line: int, col: int,
                     tok_type: TokenType) -> tuple[int, int]:
        """Read a string body starting just after the opening quote.

        Escape sequences are decoded the same way the Go lexer does.
        Returns (index after closing quote, current line number).
        """
        src = self.source
        n = len(src)
        start_line = line
        result: list[str] = []
        while i < n and src[i] != '"':
            ch = src[i]
            if ch == "\\" and i + 1 < n:
                esc = src[i + 1]
                result.append(_ESCAPES.get(esc, "\\" + esc))
                if esc == "\n":
                    line += 1
                i += 2
                continue
            if ch == "\n":
                line += 1
            result.append(ch)
            i += 1
        if i >= n:
            self._emit(TokenType.ILLEGAL, "unterminated string", start_line, col)
            return i, line
        self._emit(tok_type, "".join(result), start_line, col)
        return i + 1, line

    def _read_number(self, i: int, line: int, col: int) -> int:
        """Read an integer or float (with optional exponent)."""
        src = self.source
        n = len(src)
        start = i
        tok_type = TokenType.INT
        while i < n and _is_digit(src[i]):
            i += 1
        if i + 1 < n and src[i] == "." and _is_digit(src[i + 1]):
            tok_type = TokenType.FLOAT
            i += 1
            while i < n and _is_digit(src[i]):
                i += 1
        if i < n and src[i] in "eE":
            j = i + 1
            if j < n and src[j] in "+-":
                j += 1
            if j < n and _is_digit(src[j]):
                tok_type = TokenType.FLOAT
                i = j
                while i < n and _is_digit(src[i]):
                    i += 1
        self._emit(tok_type, src[start:i], line, col)
        return i

    def _read_rem(self, i: int, line: int, col: int) -> int:
        """Read a rem: comment through end of line; returns index of the newline."""
        src = self.source
        end = src.find("\n", i)
        if end == -1:
            end = len(src)
        text = src[i:end].strip()
        self._add_comment(TokenType.REM, text, line, col)
        return end

    def _add_comment(self, tok_type: TokenType, text: str, line: int, col: int) -> None:
        """Record a comment token.

        A comment on a line of its own becomes a statement in place. A
        comment trailing some code is hoisted to just above that line, so it
        survives conversion. Comments inside an open bracket are dropped.
        """
        own_line = len(self.tokens) == self._line_start_idx
        if not self._line_hoist_ok:
            return
        if own_line and self._depth == 0:
            self._emit(tok_type, text, line, col)
            return
        self.tokens[self._line_start_idx:self._line_start_idx] = [
            Token(tok_type, text, line, col),
            Token(TokenType.NEWLINE, "\\n", line, 0),
        ]
        self._line_start_idx += 2

    def _read_note(self, i: int, line: int, col: int) -> tuple[int, int, bool]:
        """Read a note: block comment.

        The block continues over following lines that are indented deeper
        than the note: line. Returns (index, line, at_line_start).
        """
        src = self.source
        n = len(src)
        own_line = len(self.tokens) == self._line_start_idx and self._depth == 0

        end = src.find("\n", i)
        if end == -1:
            end = n
        first = src[i:end].strip()
        if not own_line:
            # note: trailing other code behaves like a rem: comment
            self._add_comment(TokenType.REM, first, line, col)
            return end, line, False

        parts = [first] if first else []
        start_line = line
        note_indent = self._line_indent
        pos = end
        while pos < n:
            # pos is at the newline ending the previous line
            nxt = pos + 1
            indent, j = self._measure_indent(src, nxt)
            if j >= n:
                break
            if src[j] == "\n":      # blank line inside/after the block
                look = j
                # A blank line belongs to the block only if a deeper line follows
                k_indent, k = indent, j
                while k < n and src[k] == "\n":
                    k_indent, k = self._measure_indent(src, k + 1)
                if k >= n or k_indent <= note_indent:
                    break
                parts.append("")
                pos = look
                line += 1
                continue
            if indent <= note_indent:
                break
            line_end = src.find("\n", j)
            if line_end == -1:
                line_end = n
            parts.append(src[j:line_end].strip())
            pos = line_end
            line += 1

        self._emit(TokenType.NOTE, "\n".join(parts), start_line, col)
        return pos, line, False



# ============================================================================
# PARSER
# ============================================================================

# Operator precedence levels (same order as internal/parser/parser.go)
class Precedence(Enum):
    LOWEST = 1
    OR = 2
    AND = 3
    NOT = 4
    EQUALS = 5       # ==, !=
    LESSGREATER = 6  # <, >, <=, >=
    CONCAT = 7       # &
    SUM = 8          # +, -
    PRODUCT = 9      # *, /, //, %
    POWER = 10       # **
    PREFIX = 11      # -x, not x
    CALL = 12        # func(x)
    INDEX = 13       # arr[i], obj.field
    DOT = 13

PRECEDENCES: dict[TokenType, int] = {
    TokenType.OR: Precedence.OR.value,
    TokenType.AND: Precedence.AND.value,
    TokenType.EQ: Precedence.EQUALS.value,
    TokenType.NOT_EQ: Precedence.EQUALS.value,
    TokenType.LT: Precedence.LESSGREATER.value,
    TokenType.GT: Precedence.LESSGREATER.value,
    TokenType.LT_EQ: Precedence.LESSGREATER.value,
    TokenType.GT_EQ: Precedence.LESSGREATER.value,
    TokenType.AMPERSAND: Precedence.CONCAT.value,
    TokenType.PLUS: Precedence.SUM.value,
    TokenType.MINUS: Precedence.SUM.value,
    TokenType.ASTERISK: Precedence.PRODUCT.value,
    TokenType.SLASH: Precedence.PRODUCT.value,
    TokenType.INTDIV: Precedence.PRODUCT.value,
    TokenType.MODULO: Precedence.PRODUCT.value,
    TokenType.POWER: Precedence.POWER.value,
    TokenType.LPAREN: Precedence.CALL.value,
    TokenType.LBRACKET: Precedence.INDEX.value,
    TokenType.DOT: Precedence.INDEX.value,
}

# Tokens that may follow `as` or start a module path
TYPE_KEYWORDS = (
    TokenType.INTEGER, TokenType.FLOAT_TYPE, TokenType.STRING_TYPE,
    TokenType.BOOLEAN, TokenType.LIST, TokenType.TABLE,
)


class Parser:
    """Recursive descent parser for PLAIN source code."""

    def __init__(self, source: str):
        self.lexer = Lexer(source)
        self.tokens = self.lexer.tokens
        self.pos = 0
        self.errors: list[str] = []
        self._eq_is_comparison = False  # when True, = is equality (not assignment)
        self._hold_newlines = 0  # >0 while parsing the body of an inline `if ... then`

    @property
    def cur(self) -> Token:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token(TokenType.EOF, "", 0, 0)

    @property
    def peek(self) -> Token:
        if self.pos + 1 < len(self.tokens):
            return self.tokens[self.pos + 1]
        return Token(TokenType.EOF, "", 0, 0)

    def advance(self) -> Token:
        tok = self.cur
        self.pos += 1
        return tok

    def expect(self, tok_type: TokenType) -> Token:
        if self.cur.type != tok_type:
            self.errors.append(
                f"Line {self.cur.line}: expected {tok_type.name}, got {self.cur.type.name} ('{self.cur.literal}')"
            )
        return self.advance()

    def skip_newlines(self) -> None:
        if self._hold_newlines:
            return
        while self.cur.type == TokenType.NEWLINE:
            self.advance()

    def _skip_comments_before(self, *tok_types: TokenType) -> None:
        """Skip comments/newlines if they are all that separates us from one
        of tok_types (e.g. a comment sitting between a block and its `else`).
        """
        pos = self.pos
        while (pos < len(self.tokens) and self.tokens[pos].type in
               (TokenType.REM, TokenType.NOTE, TokenType.NEWLINE)):
            pos += 1
        if pos < len(self.tokens) and self.tokens[pos].type in tok_types:
            self.pos = pos

    def _parse_inline_statement(self) -> BlockStatement:
        """Parse one statement on the current line and wrap it in a block."""
        stmt = self.parse_statement()
        return BlockStatement(statements=[stmt] if stmt is not None else [])

    def parse(self) -> Program:
        """Parse the token stream into an AST."""
        program = Program()
        self.skip_newlines()
        while self.cur.type != TokenType.EOF:
            start_pos = self.pos
            stmt = self.parse_statement()
            if stmt is not None:
                program.statements.append(stmt)
            self.skip_newlines()
            if self.pos == start_pos:
                # Safety: skip any token that no rule consumed to prevent infinite loops
                self.errors.append(
                    f"Line {self.cur.line}: skipping unexpected {self.cur.type.name} ('{self.cur.literal}')"
                )
                self.advance()
        return program

    # ---- Statement Parsing ----

    def parse_statement(self) -> Statement | None:
        """Parse a single statement based on the current token."""
        tt = self.cur.type

        if tt == TokenType.VAR:
            return self.parse_var_statement()
        if tt == TokenType.FXD:
            return self.parse_fxd_statement()
        if tt == TokenType.TASK:
            return self.parse_task_statement()
        if tt == TokenType.IF:
            return self.parse_if_statement()
        if tt == TokenType.CHOOSE:
            return self.parse_choose_statement()
        if tt == TokenType.LOOP:
            return self.parse_loop_statement()
        if tt == TokenType.ATTEMPT:
            return self.parse_attempt_statement()
        if tt == TokenType.DELIVER:
            return self.parse_deliver_statement()
        if tt == TokenType.ABORT:
            return self.parse_abort_statement()
        if tt == TokenType.EXIT:
            self.advance()
            self.skip_newlines()
            return ExitStatement()
        if tt == TokenType.CONTINUE:
            self.advance()
            self.skip_newlines()
            return ContinueStatement()
        if tt == TokenType.SWAP:
            return self.parse_swap_statement()
        if tt == TokenType.RECORD:
            return self.parse_record_statement()
        if tt == TokenType.USE:
            return self.parse_use_statement()
        if tt == TokenType.REM:
            text = self.cur.literal
            self.advance()
            self.skip_newlines()
            return CommentStatement(text=text)
        if tt == TokenType.NOTE:
            text = self.cur.literal
            self.advance()
            self.skip_newlines()
            return CommentStatement(text=text, is_block=True)
        if tt == TokenType.NEWLINE:
            self.advance()
            return None
        if tt == TokenType.DEDENT:
            self.advance()  # consume the DEDENT so we don't loop forever
            return None

        # Could be assignment or expression statement
        return self.parse_expression_or_assignment()

    def parse_var_statement(self) -> VarStatement:
        """Parse: var name = expression"""
        self.advance()  # consume 'var'
        name = self.expect(TokenType.IDENT).literal
        type_name = None
        if self.cur.type == TokenType.AS:
            self.advance()
            type_name = self.cur.literal
            self.advance()
        value = None
        if self.cur.type == TokenType.ASSIGN:
            self.advance()
            value = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        return VarStatement(name=name, type_name=type_name, value=value)

    def parse_fxd_statement(self) -> FxdStatement:
        """Parse: fxd name = expression"""
        self.advance()  # consume 'fxd'
        name = self.expect(TokenType.IDENT).literal
        type_name = None
        if self.cur.type == TokenType.AS:
            self.advance()
            type_name = self.cur.literal
            self.advance()
        value = None
        if self.cur.type == TokenType.ASSIGN:
            self.advance()
            value = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        return FxdStatement(name=name, type_name=type_name, value=value)

    def parse_task_statement(self) -> TaskStatement:
        """Parse: task Name() / task Name with (params) / task Name using (params)"""
        self.advance()  # consume 'task'
        name = self.expect(TokenType.IDENT).literal
        params: list[str] = []
        is_function = False

        if self.cur.type == TokenType.USING:
            is_function = True
            self.advance()
            self.expect(TokenType.LPAREN)
            params = self._parse_param_list()
            self.expect(TokenType.RPAREN)
        elif self.cur.type == TokenType.WITH:
            is_function = False
            self.advance()
            self.expect(TokenType.LPAREN)
            params = self._parse_param_list()
            self.expect(TokenType.RPAREN)
        elif self.cur.type == TokenType.LPAREN:
            self.advance()
            if self.cur.type != TokenType.RPAREN:
                params = self._parse_param_list()
            self.expect(TokenType.RPAREN)

        self.skip_newlines()
        body = self.parse_block()
        return TaskStatement(name=name, parameters=params,
                             is_function=is_function, body=body)

    def _parse_param_list(self) -> list[tuple[str, str | None]]:
        """Parse a comma-separated parameter list with optional type annotations.

        Supports: name, name as type, name as type, name
        Returns list of (name, type_name) tuples.
        """
        params: list[tuple[str, str | None]] = []
        if self.cur.type == TokenType.IDENT:
            name = self.cur.literal
            self.advance()
            type_name = None
            if self.cur.type == TokenType.AS:
                self.advance()
                type_name = self.cur.literal
                self.advance()
            params.append((name, type_name))
        while self.cur.type == TokenType.COMMA:
            self.advance()
            if self.cur.type == TokenType.IDENT:
                name = self.cur.literal
                self.advance()
                type_name = None
                if self.cur.type == TokenType.AS:
                    self.advance()
                    type_name = self.cur.literal
                    self.advance()
                params.append((name, type_name))
        return params

    def parse_if_statement(self) -> IfStatement:
        """Parse block form:   if condition / body / else / body
           and inline form:    if condition then statement [else statement]
        """
        self.advance()  # consume 'if'
        old_eq = self._eq_is_comparison
        self._eq_is_comparison = True
        condition = self.parse_expression(Precedence.LOWEST.value)
        self._eq_is_comparison = old_eq

        inline = False
        if self.cur.type == TokenType.THEN:
            self.advance()
            inline = self.cur.type != TokenType.NEWLINE

        alternative = None
        if inline:
            # Single-line form. The inline statement consumes its own
            # trailing newline, so an `else` can only follow on the same line
            # if we stop it from doing so: check the token stream directly.
            consequence = self._parse_inline_statement_no_newline()
            if self.cur.type == TokenType.ELSE:
                self.advance()
                if self.cur.type == TokenType.IF:
                    alternative = BlockStatement(
                        statements=[self.parse_if_statement()])
                else:
                    alternative = self._parse_inline_statement()
            else:
                self.skip_newlines()
            return IfStatement(condition=condition, consequence=consequence,
                               alternative=alternative)

        self.skip_newlines()
        consequence = self.parse_block()
        self._skip_comments_before(TokenType.ELSE)
        if self.cur.type == TokenType.ELSE:
            self.advance()
            if self.cur.type == TokenType.IF:
                # else if -> nested IfStatement in a BlockStatement
                nested = self.parse_if_statement()
                alternative = BlockStatement(statements=[nested])
            elif self.cur.type != TokenType.NEWLINE:
                alternative = self._parse_inline_statement()
            else:
                self.skip_newlines()
                alternative = self.parse_block()
        return IfStatement(condition=condition, consequence=consequence,
                           alternative=alternative)

    def _parse_inline_statement_no_newline(self) -> BlockStatement:
        """Parse one statement but leave the parser on the same line, so the
        caller can see a trailing `else`."""
        self._hold_newlines += 1
        try:
            block = self._parse_inline_statement()
        finally:
            self._hold_newlines -= 1
        return block

    def parse_choose_statement(self) -> ChooseStatement:
        """Parse: choose expr / choice val / ... / default ..."""
        self.advance()  # consume 'choose'
        value = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        if self.cur.type != TokenType.INDENT:
            return ChooseStatement(value=value)
        self.advance()  # consume INDENT
        self.skip_newlines()
        choices: list[ChoiceClause] = []
        default_block = None
        while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
            if self.cur.type == TokenType.CHOICE:
                self.advance()
                old_eq = self._eq_is_comparison
                self._eq_is_comparison = True
                choice_val = self.parse_expression(Precedence.LOWEST.value)
                self._eq_is_comparison = old_eq
                self.skip_newlines()
                body = self.parse_block()
                choices.append(ChoiceClause(value=choice_val, body=body))
            elif self.cur.type == TokenType.DEFAULT:
                self.advance()
                self.skip_newlines()
                default_block = self.parse_block()
            else:
                self.skip_newlines()
                if self.cur.type not in (TokenType.CHOICE, TokenType.DEFAULT,
                                          TokenType.DEDENT, TokenType.EOF):
                    self.advance()
        if self.cur.type == TokenType.DEDENT:
            self.advance()
        return ChooseStatement(value=value, choices=choices,
                               default=default_block)

    def parse_loop_statement(self) -> LoopStatement:
        """Parse various loop forms:
           loop condition            (while-loop)
           loop i from a to b        (counting)
           loop i from a to b step s (counting with step)
           loop item in collection   (iteration)
        """
        self.advance()  # consume 'loop'
        stmt = LoopStatement()

        if self.cur.type in (TokenType.NEWLINE, TokenType.INDENT, TokenType.EOF):
            # Infinite loop: bare `loop`
            pass
        # Check for counting/iteration loop: next token is IDENT
        elif self.cur.type == TokenType.IDENT:
            var_name = self.cur.literal
            # Look ahead to see if it's 'from' or 'in'
            if self.peek.type == TokenType.FROM:
                # Counting loop: loop i from a to b [step s]
                stmt.variable = var_name
                self.advance()  # consume var name
                self.advance()  # consume 'from'
                stmt.start = self.parse_expression(Precedence.LOWEST.value)
                self.expect(TokenType.TO)
                stmt.end = self.parse_expression(Precedence.LOWEST.value)
                if self.cur.type == TokenType.STEP:
                    self.advance()
                    stmt.step = self.parse_expression(Precedence.LOWEST.value)
            elif self.peek.type == TokenType.IN:
                # Iteration loop: loop item in collection
                stmt.variable = var_name
                self.advance()  # consume var name
                self.advance()  # consume 'in'
                stmt.iterable = self.parse_expression(Precedence.LOWEST.value)
            else:
                # while-style with expression starting with identifier
                old_eq = self._eq_is_comparison
                self._eq_is_comparison = True
                stmt.condition = self.parse_expression(Precedence.LOWEST.value)
                self._eq_is_comparison = old_eq
        else:
            # while-style loop
            old_eq = self._eq_is_comparison
            self._eq_is_comparison = True
            stmt.condition = self.parse_expression(Precedence.LOWEST.value)
            self._eq_is_comparison = old_eq

        self.skip_newlines()
        stmt.body = self.parse_block()
        return stmt

    def parse_attempt_statement(self) -> AttemptStatement:
        """Parse: attempt / body / handle [error] / body / ensure / body"""
        self.advance()  # consume 'attempt'
        self.skip_newlines()
        body = self.parse_block()
        handlers: list[HandleClause] = []
        ensure_block = None

        self._skip_comments_before(TokenType.HANDLE, TokenType.ENSURE)
        while self.cur.type == TokenType.HANDLE:
            self.advance()
            error_name = None
            pattern = None
            if self.cur.type not in (TokenType.NEWLINE, TokenType.EOF,
                                      TokenType.INDENT):
                # handle "text"  /  handle err  /  handle err as string
                pattern = self.parse_expression(Precedence.LOWEST.value)
                if self.cur.type == TokenType.AS:
                    self.advance()  # consume 'as'
                    if (self.cur.type in TYPE_KEYWORDS or
                            self.cur.type == TokenType.IDENT):
                        self.advance()  # consume type name
                    else:
                        self.errors.append(
                            f"Line {self.cur.line}: expected type name after "
                            f"'as' in handle clause")
                if isinstance(pattern, Identifier):
                    # A bare name binds the error message; it is not a pattern
                    error_name = pattern.value
                    pattern = None
            self.skip_newlines()
            handler_body = self.parse_block()
            handlers.append(HandleClause(pattern=pattern,
                                          error_name=error_name,
                                          body=handler_body))
            self._skip_comments_before(TokenType.HANDLE, TokenType.ENSURE)

        if self.cur.type == TokenType.ENSURE:
            self.advance()
            self.skip_newlines()
            ensure_block = self.parse_block()

        return AttemptStatement(body=body, handlers=handlers,
                                ensure=ensure_block)

    def parse_deliver_statement(self) -> DeliverStatement:
        """Parse: deliver [expression]"""
        self.advance()  # consume 'deliver'
        value = None
        if self.cur.type not in (TokenType.NEWLINE, TokenType.EOF,
                                  TokenType.DEDENT):
            value = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        return DeliverStatement(return_value=value)

    def parse_abort_statement(self) -> AbortStatement:
        """Parse: abort [expression]"""
        self.advance()  # consume 'abort'
        msg = None
        if self.cur.type not in (TokenType.NEWLINE, TokenType.EOF,
                                  TokenType.DEDENT):
            msg = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        return AbortStatement(message=msg)

    def parse_swap_statement(self) -> SwapStatement:
        """Parse: swap a, b"""
        self.advance()  # consume 'swap'
        left = self.parse_expression(Precedence.LOWEST.value)
        self.expect(TokenType.COMMA)
        right = self.parse_expression(Precedence.LOWEST.value)
        self.skip_newlines()
        return SwapStatement(left=left, right=right)

    def parse_record_statement(self) -> RecordStatement:
        """Parse: record Name: / record Name based on Parent:"""
        self.advance()  # consume 'record'
        name = self.expect(TokenType.IDENT).literal
        stmt = RecordStatement(name=name)

        # Handle optional 'based on Parent'
        if self.cur.type == TokenType.BASED:
            self.advance()  # consume 'based'
            if self.cur.type == TokenType.ON:
                self.advance()  # consume 'on'
            if self.cur.type == TokenType.IDENT:
                stmt.based_on.append(self.cur.literal)
                self.advance()

        # Consume optional colon after record name / parent
        if self.cur.type == TokenType.COLON:
            self.advance()

        self.skip_newlines()

        if self.cur.type == TokenType.INDENT:
            self.advance()
            self.skip_newlines()
            while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
                if self.cur.type == TokenType.BASED:
                    # based on ParentRecord
                    self.advance()
                    if self.cur.type == TokenType.ON:
                        self.advance()
                    if self.cur.type == TokenType.IDENT:
                        stmt.based_on.append(self.cur.literal)
                        self.advance()
                elif self.cur.type == TokenType.WITH:
                    # with OtherRecord (composition)
                    self.advance()
                    if self.cur.type == TokenType.IDENT:
                        stmt.with_records.append(self.cur.literal)
                        self.advance()
                elif self.cur.type == TokenType.IDENT:
                    field_name = self.cur.literal
                    self.advance()
                    type_name = ""
                    if self.cur.type == TokenType.AS:
                        self.advance()
                        type_name = self.cur.literal
                        self.advance()
                    default_val = None
                    if self.cur.type == TokenType.ASSIGN:
                        self.advance()
                        default_val = self.parse_expression(Precedence.LOWEST.value)
                    stmt.fields.append(RecordField(name=field_name,
                                                    type_name=type_name,
                                                    default_value=default_val))
                else:
                    # Skip unexpected tokens to prevent infinite loop
                    self.advance()
                self.skip_newlines()
            if self.cur.type == TokenType.DEDENT:
                self.advance()
        return stmt

    def parse_use_statement(self) -> UseStatement:
        """Parse: use: / assemblies: / modules: / tasks: sections."""
        self.advance()  # consume 'use'
        # Consume optional colon
        if self.cur.type == TokenType.COLON:
            self.advance()
        self.skip_newlines()

        stmt = UseStatement()

        if self.cur.type != TokenType.INDENT:
            return stmt
        self.advance()  # consume INDENT
        self.skip_newlines()

        while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
            if self.cur.type == TokenType.ASSEMBLIES:
                self.advance()  # consume 'assemblies'
                if self.cur.type == TokenType.COLON:
                    self.advance()
                self.skip_newlines()
                if self.cur.type == TokenType.INDENT:
                    self.advance()
                    self.skip_newlines()
                    while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
                        if self.cur.type == TokenType.IDENT:
                            stmt.assemblies.append(self._parse_dotted_name())
                        else:
                            self.advance()
                        self.skip_newlines()
                    if self.cur.type == TokenType.DEDENT:
                        self.advance()

            elif self.cur.type == TokenType.MODULES:
                self.advance()  # consume 'modules'
                if self.cur.type == TokenType.COLON:
                    self.advance()
                self.skip_newlines()
                if self.cur.type == TokenType.INDENT:
                    self.advance()
                    self.skip_newlines()
                    while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
                        if (self.cur.type == TokenType.IDENT or
                                self.cur.type in TYPE_KEYWORDS):
                            stmt.modules.append(self._parse_dotted_name())
                        else:
                            self.advance()
                        self.skip_newlines()
                    if self.cur.type == TokenType.DEDENT:
                        self.advance()

            elif self.cur.type == TokenType.TASKS:
                self.advance()  # consume 'tasks'
                if self.cur.type == TokenType.COLON:
                    self.advance()
                self.skip_newlines()
                if self.cur.type == TokenType.INDENT:
                    self.advance()
                    self.skip_newlines()
                    while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
                        if self.cur.type == TokenType.IDENT:
                            stmt.tasks.append(self._parse_dotted_name())
                        else:
                            self.advance()
                        self.skip_newlines()
                    if self.cur.type == TokenType.DEDENT:
                        self.advance()
            else:
                self.advance()
            self.skip_newlines()

        if self.cur.type == TokenType.DEDENT:
            self.advance()
        return stmt

    def _parse_dotted_name(self) -> str:
        """Parse a dotted identifier like 'mathlib.geometry.Add'."""
        name = self.cur.literal
        self.advance()
        while self.cur.type == TokenType.DOT:
            self.advance()  # consume '.'
            if self.cur.literal and _is_letter(self.cur.literal[0]):
                name += "." + self.cur.literal
                self.advance()
            else:
                break
        return name

    def parse_block(self) -> BlockStatement:
        """Parse an indented block of statements."""
        block = BlockStatement()
        if self.cur.type != TokenType.INDENT:
            return block
        self.advance()  # consume INDENT
        self.skip_newlines()
        while self.cur.type not in (TokenType.DEDENT, TokenType.EOF):
            stmt = self.parse_statement()
            if stmt is not None:
                block.statements.append(stmt)
            self.skip_newlines()
        if self.cur.type == TokenType.DEDENT:
            self.advance()
        return block

    # Map compound assignment token types to their arithmetic operator
    COMPOUND_ASSIGN_OPS: dict[TokenType, str] = {
        TokenType.PLUS_ASSIGN: "+",
        TokenType.MINUS_ASSIGN: "-",
        TokenType.STAR_ASSIGN: "*",
        TokenType.SLASH_ASSIGN: "/",
        TokenType.MOD_ASSIGN: "%",
        TokenType.CONCAT_ASSIGN: "&",
    }

    def parse_expression_or_assignment(self) -> Statement:
        """Parse an expression statement or assignment."""
        expr = self.parse_expression(Precedence.LOWEST.value)
        # Check for assignment: ident = expr or obj.field = expr or arr[i] = expr
        if self.cur.type == TokenType.ASSIGN:
            self.advance()
            value = self.parse_expression(Precedence.LOWEST.value)
            self.skip_newlines()
            return AssignStatement(name=expr, value=value)
        # Check for compound assignment: x += expr, x -= expr, etc.
        if self.cur.type in self.COMPOUND_ASSIGN_OPS:
            op = self.COMPOUND_ASSIGN_OPS[self.cur.type]
            self.advance()
            rhs = self.parse_expression(Precedence.LOWEST.value)
            # Desugar: x += expr → x = x + expr (stored with compound_op for converters)
            value = InfixExpression(left=expr, operator=op, right=rhs)
            self.skip_newlines()
            return AssignStatement(name=expr, value=value, compound_op=op)
        self.skip_newlines()
        return ExpressionStatement(expression=expr)

    # ---- Expression Parsing (Pratt parser) ----

    def parse_expression(self, precedence: int) -> Expression:
        """Parse an expression with the given precedence."""
        left = self.parse_prefix()
        if left is None:
            self.errors.append(
                f"Line {self.cur.line}: unexpected token {self.cur.type.name} ('{self.cur.literal}')"
            )
            self.advance()
            return Identifier(value="<error>")

        while (self.cur.type not in (TokenType.NEWLINE, TokenType.EOF,
                                      TokenType.DEDENT) and
               precedence < self._peek_precedence()):
            left = self.parse_infix(left)

        return left

    def _peek_precedence(self) -> int:
        if self._eq_is_comparison and self.cur.type == TokenType.ASSIGN:
            return Precedence.EQUALS.value
        return PRECEDENCES.get(self.cur.type, Precedence.LOWEST.value)

    def parse_prefix(self) -> Expression | None:
        """Parse a prefix expression or primary."""
        tt = self.cur.type

        if tt == TokenType.IDENT:
            ident = Identifier(value=self.cur.literal)
            self.advance()
            return ident

        if tt == TokenType.INT:
            val = int(self.cur.literal)
            self.advance()
            return IntegerLiteral(value=val)

        if tt == TokenType.FLOAT:
            val = float(self.cur.literal)
            self.advance()
            return FloatLiteral(value=val)

        if tt == TokenType.STRING:
            val = self.cur.literal
            self.advance()
            return StringLiteral(value=val)

        if tt == TokenType.VSTRING:
            val = self.cur.literal
            self.advance()
            return InterpolatedString(value=val)

        if tt == TokenType.TRUE:
            self.advance()
            return BooleanLiteral(value=True)

        if tt == TokenType.FALSE:
            self.advance()
            return BooleanLiteral(value=False)

        if tt == TokenType.NULL:
            self.advance()
            return NullLiteral()

        if tt == TokenType.MINUS:
            self.advance()
            right = self.parse_expression(Precedence.PREFIX.value)
            return PrefixExpression(operator="-", right=right)

        if tt == TokenType.NOT:
            self.advance()
            # Same binding power as unary minus, as in the Go parser:
            # `not a == b` means `(not a) == b`.
            right = self.parse_expression(Precedence.PREFIX.value)
            return PrefixExpression(operator="not", right=right)

        if tt == TokenType.LPAREN:
            self.advance()  # consume '('
            expr = self.parse_expression(Precedence.LOWEST.value)
            self.expect(TokenType.RPAREN)
            return expr

        if tt == TokenType.LBRACKET:
            return self.parse_list_literal()

        if tt == TokenType.LBRACE:
            return self.parse_table_literal()

        return None

    def parse_infix(self, left: Expression) -> Expression:
        """Parse an infix expression (binary op, call, index, dot)."""
        tt = self.cur.type

        if tt == TokenType.LPAREN:
            # Function call
            self.advance()  # consume '('
            if (self.cur.type == TokenType.IDENT and
                    self.peek.type == TokenType.COLON):
                return self._parse_record_literal(left)
            args = self._parse_expression_list(TokenType.RPAREN)
            self.expect(TokenType.RPAREN)
            return CallExpression(function=left, arguments=args)

        if tt == TokenType.LBRACKET:
            # Index expression
            self.advance()  # consume '['
            index = self.parse_expression(Precedence.LOWEST.value)
            self.expect(TokenType.RBRACKET)
            return IndexExpression(left=left, index=index)

        if tt == TokenType.DOT:
            # Dot access
            self.advance()  # consume '.'
            field_name = self.expect(TokenType.IDENT).literal
            return DotExpression(left=left, right=field_name)

        # Binary operators
        prec = self._peek_precedence()
        op = self.cur.literal
        # Map keyword operators to their string representation
        if tt == TokenType.AND:
            op = "and"
        elif tt == TokenType.OR:
            op = "or"
        self.advance()
        if tt == TokenType.POWER:
            prec -= 1  # ** is right-associative
        right = self.parse_expression(prec)
        return InfixExpression(left=left, operator=op, right=right)

    def _parse_record_literal(self, type_expr: Expression) -> RecordLiteral:
        """Parse the fields of TypeName(field: value, ...); '(' is consumed."""
        lit = RecordLiteral(type_name=type_expr)
        while self.cur.type == TokenType.IDENT and self.peek.type == TokenType.COLON:
            name = self.cur.literal
            self.advance()  # field name
            self.advance()  # ':'
            lit.fields.append((name, self.parse_expression(Precedence.LOWEST.value)))
            if self.cur.type != TokenType.COMMA:
                break
            self.advance()
        self.expect(TokenType.RPAREN)
        return lit

    def _parse_expression_list(self, end: TokenType) -> list[Expression]:
        """Parse a comma-separated list of expressions."""
        args: list[Expression] = []
        if self.cur.type == end:
            return args
        args.append(self.parse_expression(Precedence.LOWEST.value))
        while self.cur.type == TokenType.COMMA:
            self.advance()
            if self.cur.type == end:
                break
            args.append(self.parse_expression(Precedence.LOWEST.value))
        return args

    def parse_list_literal(self) -> ListLiteral:
        """Parse: [expr, expr, ...]"""
        self.advance()  # consume '['
        elements = self._parse_expression_list(TokenType.RBRACKET)
        self.expect(TokenType.RBRACKET)
        return ListLiteral(elements=elements)

    def parse_table_literal(self) -> TableLiteral:
        """Parse: {key: value, key: value, ...}"""
        self.advance()  # consume '{'
        pairs: list[tuple[Expression, Expression]] = []
        while self.cur.type != TokenType.RBRACE and self.cur.type != TokenType.EOF:
            key = self.parse_expression(Precedence.LOWEST.value)
            self.expect(TokenType.COLON)
            value = self.parse_expression(Precedence.LOWEST.value)
            pairs.append((key, value))
            if self.cur.type == TokenType.COMMA:
                self.advance()
        self.expect(TokenType.RBRACE)
        return TableLiteral(pairs=pairs)


def parse_plain(source: str) -> tuple[Program, list[str]]:
    """Convenience function to parse PLAIN source code.

    Returns:
        (program, errors) tuple
    """
    parser = Parser(source)
    program = parser.parse()
    return program, parser.errors
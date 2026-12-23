# PLAIN User Guide

> **Your complete reference for the PLAIN programming language** 📖

PLAIN — **Programming Language: Able, Intuitive, and Natural** — is a teaching-oriented programming language designed to make learning to program accessible and enjoyable. This guide covers everything you need to get started and work effectively with PLAIN.

---

## Table of Contents

1. [Introduction](#introduction)
2. [Installation](#installation)
3. [Your First Program](#your-first-program)
4. [Using the REPL](#using-the-repl)
5. [Using the IDE](#using-the-ide)
6. [Command Line Reference](#command-line-reference)
7. [Language Basics](#language-basics)
8. [Control Flow](#control-flow)
9. [Working with Data](#working-with-data)
10. [Creating Tasks](#creating-tasks)
11. [Error Handling](#error-handling)
12. [Records](#records)
13. [Scope Rules](#scope-rules)
14. [Modules and Imports](#modules-and-imports)
15. [Debugging](#debugging)
16. [Best Practices](#best-practices)
17. [Advanced Console Output](#advanced-console-output)
18. [Interactive TUI Programs](#interactive-tui-programs)
19. [Python ↔ PLAIN Converter](#python--plain-converter)

---

## Introduction

### What is PLAIN?

PLAIN is a programming language built for **learning**. It was designed from the ground up with these principles:

- **Readable syntax** — Code reads almost like English. Keywords like `display`, `deliver`, `attempt`, and `choose` say what they mean.
- **Helpful guardrails** — Features like mandatory type prefixes, no variable shadowing, and immutable parameters prevent common beginner mistakes before they happen.
- **Complete toolset** — PLAIN comes with an interpreter, interactive REPL, and a full-featured IDE with debugging support.

### Who is PLAIN For?

- **Students** learning to program for the first time
- **Teachers** looking for a clean language to teach programming concepts
- **Self-learners** who want a friendly introduction to programming
- **Anyone** who appreciates clear, readable code

### What Can You Build?

PLAIN is designed for learning, but it's also capable of real-world applications:

- **Console applications** — Interactive programs with user input and output
- **Terminal UI (TUI)** — Full-screen interactive programs with menus, panels, real-time input, and mouse support
- **File processing** — Read, write, and manipulate text and binary files
- **Data analysis** — Process CSV files, calculate statistics, generate reports
- **Serial communication** — Interface with GPS receivers, sensors, and instruments via RS-232/RS-485
- **Network applications** — TCP/UDP clients and servers for data acquisition and communication
- **Marine electronics** — Read NMEA 0183 data from GPS, AIS, and other marine instruments
- **Automation scripts** — Automate repetitive tasks with file operations and timers
- **Educational projects** — Learn programming concepts with immediate, practical applications

With 115+ built-in functions covering strings, math, files, networking, serial I/O, TUI, and more, PLAIN grows with you from "Hello, World!" to full-screen interactive applications.

### Design Philosophy

PLAIN makes the programmer's **intent** explicit:

| PLAIN                       | Other Languages         | Why?                                           |
| --------------------------- | ----------------------- | ---------------------------------------------- |
| `task Greet with (name)`    | `def greet(name)`       | `with` means "procedure" — no return value     |
| `task Add using (a, b)`     | `def add(a, b)`         | `using` means "function" — must return a value |
| `deliver result`            | `return result`         | Clearer metaphor for producing a value         |
| `fxd PI as float = 3.14`    | `const PI = 3.14`       | `fxd` (fixed) — explicit, memorable            |
| `rem: this is a comment`    | `# this is a comment`   | `rem:` (remark) — no ambiguity                 |
| `attempt / handle / ensure` | `try / catch / finally` | Natural English words                          |

---

## Installation

### Prerequisites

- **Go** 1.21 or later (for the interpreter)
- **Python** 3.10+ with **PyQt6** (for the IDE, optional)

### Building from Source

```bash
# Clone the repository
git clone <repository-url>
cd PLAIN

# Build the interpreter
go build -o plain ./cmd/plain/

# Verify it works
./plain --version

# (Optional) Build the IDE
pip install PyQt6
```

### Verifying Your Installation

```bash
# Check the version
./plain --version
# You should see: "PLAIN 1.0.1"

# Start the REPL
./plain
# You should see: "PLAIN Language REPL v1.0.1"
# Type :quit to exit

# Run a program
echo 'task Main()
    display("Hello!")' > test.plain
./plain test.plain
# Should display: Hello!
```

---

## Your First Program

Create a file called `hello.plain`:

```plain
rem: My first PLAIN program!

task Main()
    display("Hello, World!")
    display("I'm learning PLAIN!")
```

Run it:

```bash
go run ./cmd/plain/ hello.plain
```

Output:

```
Hello, World!
I'm learning PLAIN!
```

Every PLAIN program needs a `task Main()` — that's where execution begins. Everything inside Main must be **indented** (4 spaces recommended).

---

## Using the REPL

The **REPL** (Read-Eval-Print Loop) lets you try PLAIN code interactively without creating a file.

### Starting the REPL

```bash
go run ./cmd/plain/
# Or: go run ./cmd/plain/ -repl
```

### REPL Commands

| Command    | Shortcut | Description                             |
| ---------- | -------- | --------------------------------------- |
| `:help`    | `:h`     | Show available commands                 |
| `:quit`    | `:q`     | Exit the REPL                           |
| `:clear`   | `:c`     | Clear the screen                        |
| `:env`     | `:e`     | Show all current variables              |
| `:history` | `:hist`  | Show command history                    |
| `:reset`   | `:r`     | Reset environment (clear all variables) |

### Example Session

```
PLAIN Language REPL v1.0.1
Type :help for commands, :quit to exit

>>> var x = 42
>>> display(x * 2)
84
>>> var name = "PLAIN"
>>> display(v"Hello, {name}!")
Hello, PLAIN!
>>> :env
name = "PLAIN"
x = 42
>>> :quit
```

The REPL is great for experimenting with expressions, testing functions, and exploring the language.

---

## Using the IDE

PLAIN includes a full-featured IDE built with PyQt6.

### Launching the IDE

```bash
go run ./cmd/plain-ide/
# Or: python -m plain_ide.main
```

### Keyboard Shortcuts

| Shortcut       | Action               |
| -------------- | -------------------- |
| **File**       |                      |
| `Ctrl+N`       | New file             |
| `Ctrl+O`       | Open file            |
| `Ctrl+Shift+O` | Open folder          |
| `Ctrl+S`       | Save                 |
| `Ctrl+Shift+S` | Save as              |
| `Ctrl+Q`       | Quit                 |
| **Edit**       |                      |
| `Ctrl+Z`       | Undo                 |
| `Ctrl+Shift+Z` | Redo                 |
| `Ctrl+X`       | Cut                  |
| `Ctrl+C`       | Copy                 |
| `Ctrl+V`       | Paste                |
| `Ctrl+F`       | Find                 |
| `Ctrl+H`       | Find and Replace     |
| `Ctrl+,`       | Preferences          |
| **View**       |                      |
| `Ctrl+B`       | Toggle file browser  |
| `` Ctrl+` ``   | Toggle terminal      |
| `Ctrl+D`       | Toggle debug panel   |
| **Run**        |                      |
| `F5`           | Run program          |
| `Ctrl+F5`      | Run in External Term |
| `Shift+F5`     | Stop program         |
| **Debug**      |                      |
| `F6`           | Start debugging      |
| `F9`           | Toggle breakpoint    |
| `F10`          | Step over            |
| `F11`          | Step into            |
| `F8`           | Continue             |
| **Help**       |                      |
| `F1`           | Quick reference      |

### IDE Features

- **Syntax highlighting** with theme support (light and dark themes)
- **File browser** panel for navigating your project
- **Integrated terminal** for running programs
- **Find & Replace** with full search capabilities
- **Debugger** with breakpoints, stepping, and variable inspection
- **Session persistence** — remembers open files and layout
- **Bookmarks** for quick navigation within files
- **Project root configuration** — set a base directory for module imports (see [Configuring Project Root](#configuring-project-root-for-modules))
- **Nested scope coloring** — BlueJ-style colored backgrounds showing block nesting at a glance (see [Nested Scope Coloring](#nested-scope-coloring))

### Nested Scope Coloring

The editor can paint nested, colored backgrounds behind each block of code — similar to BlueJ — so you can see where a `task`, `loop`, `if`, `attempt`, etc. body starts and ends just by looking at the background, instead of only inferring it from indentation. Each level of nesting gets its own color, drawn behind the syntax-highlighted text.

Scope ranges are recomputed automatically a moment after you stop typing, so the boxes stay accurate as you edit — even while a block is mid-edit and not yet valid syntax.

**To toggle it on or off:**

- **View** menu → **Show Nested Scope Coloring**, or
- **Settings → Preferences** (`Ctrl+,`) → **Editor** tab → **"Show nested scope boxes"**

Both controls stay in sync with each other.

**To customize the colors:**

1. Open **Settings → Preferences** (`Ctrl+,`) → **Editor** tab
2. Under **Nested Scope Coloring**, click a depth's color swatch to open a color picker and choose a custom color for that nesting level
3. Click **Reset to Theme Defaults** at any time to go back to the colors defined by your current UI theme

If you never customize the colors, they automatically follow whichever UI theme you have selected (**View → Theme → UI Theme**), so switching themes keeps the scope colors looking coherent with the rest of the IDE.

### Configuring Project Root for Modules

If your project has shared libraries in a common directory, you can configure the IDE to use a **project root** for module resolution. This allows files in subdirectories to import from parent directories.

**Example Project Structure:**
```
my_project/
├── lib/              # Shared library modules
│   ├── utils.plain
│   └── helpers.plain
└── solutions/        # Your solution files
    ├── solution1.plain
    └── solution2.plain
```

**To configure:**

1. Open **Settings → Preferences** (`Ctrl+,`)
2. Go to the **Runtime** tab
3. In "Project Root (Module Resolution)", click **Browse...**
4. Select your project root directory (e.g., `/path/to/my_project`)
5. Click **OK**

**Now your solution files can import from lib:**
```plain
use:
    tasks:
        lib.utils.SomeTask
```

When you run files with `F5`, the IDE automatically passes `--project-root` to the interpreter, allowing imports from the project root instead of just the file's directory.

**See also:** [IDE_Project_Root_Setup.md](IDE_Project_Root_Setup.md) for detailed instructions.

---

## Command Line Reference

```
Usage:
  plain                              Start interactive REPL
  plain <file.plain>                 Run a PLAIN program
  plain -repl, -i                    Start interactive REPL
  plain -lex <file.plain>            Show tokens (lexer output)
  plain -parse <file.plain>          Show AST (parser output)
  plain -analyze <file.plain>        Run semantic analysis
  plain --debug <file.plain>         Run in debug mode
  plain --version, -v                Show the PLAIN version
  plain -help, -h                    Show help message

Global options:
  --project-root=<dir>               Set project root for module resolution
  --project-root <dir>               (allows imports from project root)

Examples:
  plain myfile.plain
  plain --project-root=/path/to/project solutions/solution1.plain
  plain --project-root=. solutions/solution1.plain
```

### Developer Flags

These flags are useful for understanding how PLAIN processes your code:

| Flag       | Description                                                  |
| ---------- | ------------------------------------------------------------ |
| `-lex`     | Shows how the lexer breaks your code into tokens             |
| `-parse`   | Shows the abstract syntax tree (AST) the parser builds       |
| `-analyze` | Runs semantic analysis to check for errors without executing |
| `--debug`  | Runs in debug mode with breakpoint support                   |

### Project Root Flag

The `--project-root` flag sets the base directory for module resolution. This is useful when your project has shared libraries in a common directory.

**Without `--project-root`:** Modules are resolved from the directory containing the file being run.

**With `--project-root`:** Modules are resolved from the specified directory, allowing files in subdirectories to import from parent directories.

**Example:**
```bash
# Project structure:
# my_project/
#   lib/utils.plain
#   solutions/solution1.plain

# Run from anywhere:
cd /path/to/my_project
plain --project-root=. solutions/solution1.plain

# Now solution1.plain can import from lib/
```

**See also:** [Project_Root_Flag.md](Project_Root_Flag.md) for detailed documentation.

**IDE Users:** The PLAIN IDE can be configured to automatically use `--project-root`. See [Configuring Project Root](#configuring-project-root-for-modules) above.

---

## Language Basics

### Variables

Create variables with `var` and constants with `fxd`:

```plain
var age = 25              rem: Mutable variable
var name = "Alice"        rem: Can be changed later
fxd PI as float = 3.14   rem: Constant — cannot be changed
```

### Type System

PLAIN has six data types:

| Type    | Keyword   | Prefix | Examples           |
| ------- | --------- | ------ | ------------------ |
| Integer | `integer` | `int`  | `42`, `-7`, `0`    |
| Float   | `float`   | `flt`  | `3.14`, `-0.5`     |
| String  | `string`  | `str`  | `"hello"`, `""`    |
| Boolean | `boolean` | `bln`  | `true`, `false`    |
| List    | `list`    | `lst`  | `[1, 2, 3]`        |
| Table   | `table`   | `tbl`  | `{"key": "value"}` |

### Type Inference with Prefixes

PLAIN can infer a variable's type from its name prefix:

```plain
var intCount = 0          rem: Integer (int prefix)
var fltPrice = 9.99       rem: Float (flt prefix)
var strName = "Alice"     rem: String (str prefix)
var blnReady = true       rem: Boolean (bln prefix)
var lstItems = [1, 2, 3]  rem: List (lst prefix)
var tblData = {}          rem: Table (tbl prefix)
```

### Explicit Types

Use `as` for explicit type declaration:

```plain
var score as integer = 95
var temperature as float = 72.5
var greeting as string = "Hello"
```

### Assignment Operators

```plain
x = 10        rem: Assignment
x += 5        rem: Add and assign (x = x + 5)
x -= 3        rem: Subtract and assign
x *= 2        rem: Multiply and assign
x /= 4        rem: Divide and assign
s &= "!"     rem: Concatenate and assign (strings)
```

### Swapping Values

You can swap the values of two variables using the `swap` statement:

```plain
var a = 1
var b = 2
swap a, b
rem: Now a is 2, b is 1
```

### Operators

**Arithmetic**: `+`, `-`, `*`, `/`, `%` (modulo), `**` (power)

**Comparison**: `==`, `!=`, `<`, `>`, `<=`, `>=`

**Logical**: `and`, `or`, `not`

**String**: `&` (concatenation)

### Strings

```plain
rem: Concatenation
var greeting = "Hello" & ", " & "World!"

rem: Interpolation
var name = "Alice"
display(v"Hello, {name}!")       rem: Hello, Alice!

rem: Escape sequences in display
display("Line 1\nLine 2")       rem: Note: \n handled at display level
```

---

## Control Flow

### If / Else

```plain
if temperature > 80
    display("It's hot!")
else
    display("Nice weather.")
```

PLAIN uses **nested if/else** for multiple branches (no `elif`):

```plain
if score >= 90
    display("A")
else
    if score >= 80
        display("B")
    else
        if score >= 70
            display("C")
        else
            display("F")
```

### Choose / Choice / Default

For matching a value against specific options:

```plain
choose day
    choice "Monday"
        display("Start of week")
    choice "Friday"
        display("Almost weekend!")
    default
        display("Regular day")
```

### Loops

**Counting loop:**

```plain
loop i from 1 to 10
    display(i)

loop i from 10 to 0 step -2
    display(i)
```

**Collection loop (for-each):**

```plain
var fruits = ["apple", "banana", "cherry"]
loop fruit in fruits
    display(fruit)
```

**Loop control:**

```plain
loop i from 1 to 100
    if i > 10
        exit           rem: Break out of the loop
    if i % 2 == 0
        continue       rem: Skip to next iteration
    display(i)
```

---

## Working with Data

### Lists

```plain
var colors = ["red", "green", "blue"]

rem: Access by index (0-based)
display(colors[0])             rem: "red"

rem: Modify
append(colors, "yellow")       rem: Add to end
insert(colors, 1, "orange")   rem: Insert at position
remove(colors, "green")        rem: Remove by value
var item = pop(colors, 0)      rem: Remove by index, return item

rem: Query
display(len(colors))           rem: Length
display(contains(colors, "blue"))  rem: true/false

rem: Transform
sort(colors)                   rem: Sort in place
reverse(colors)                rem: Reverse in place

rem: Analyze
var scores = [85, 92, 78, 95, 88]
display(min(scores))           rem: 78
display(max(scores))           rem: 95
display(sum(scores))           rem: 438
```

### Tables

```plain
var person = {"name": "Alice", "age": 30, "city": "Portland"}

rem: Access
display(person["name"])         rem: "Alice"

rem: Modify
person["email"] = "alice@test.com"   rem: Add/update
remove(person, "city")               rem: Remove

rem: Query
display(has_key(person, "email"))    rem: true
var allKeys = keys(person)           rem: List of keys
var allVals = values(person)         rem: List of values
```

### Type Conversion

```plain
var s = "42"
var n = to_int(s)              rem: String → Integer
var f = to_float(s)            rem: String → Float
var str = to_string(42)        rem: Any → String
var b = to_bool(1)             rem: Any → Boolean
var bin = to_bin(255)           rem: Integer/String/Boolean → Binary string ("11111111")
var hex = to_hex(255)           rem: Integer/String/Boolean → Hex string ("FF")
var text = from_hex("48 69")    rem: Hex character codes → String ("Hi"); from_bin() does the same for binary
var fromBin = to_int("0b1010")  rem: Binary string → Integer (10)
var fromHex = to_int("0xFF")    rem: Hex string → Integer (255)

rem: Type checking
display(is_int(42))            rem: true
display(is_string("hi"))      rem: true
display(is_list([1,2]))       rem: true
```

### Working with Files

```plain
rem: Simple file operations
var content = read_file("data.txt")
write_file("output.txt", "Hello, file!")
var lines = read_lines("data.txt")

rem: Handle-based file I/O (for more control)
var file = open("data.txt", "r")
var line = read_line(file)
close(file)

rem: Use script_dir() to create files relative to your script
var dataFile = join_path(script_dir(), "data.txt")
write_file(dataFile, "This file is in the script's directory!")
```

### Serial Port Communication

```plain
rem: List available ports
var ports = serial_ports()
display(ports)

rem: Open a serial port (GPS receiver example)
var gps = serial_open("/dev/ttyUSB0", 4800)
serial_set_timeout(gps, 5000)  rem: 5 second timeout

rem: Read NMEA sentences
var sentence = serial_read_line(gps)
display(sentence)

serial_close(gps)
```

### Network Communication

```plain
rem: TCP client (connect to NMEA server)
var conn = net_connect("192.168.1.100", 10110)
net_set_timeout(conn, 5000)

rem: Read data
var data = net_read_line(conn)
display(data)

rem: Send data
net_write(conn, "Hello, server!\r\n")

net_close(conn)

rem: TCP server
var listener = net_listen(8080)
display("Server listening on port 8080")
var client = net_accept(listener)  rem: Blocks until connection
net_write(client, "Welcome!\r\n")
net_close(client)
net_close(listener)
```

**Handle Types:** Functions like `open()`, `serial_open()`, and `net_connect()` return **handle** values. These are opaque types that represent open resources. Always close handles when done to free system resources.

See [STDLIB.md](STDLIB.md) for complete documentation of all I/O functions.

---

## Creating Tasks

### Procedures (with)

Procedures perform actions but don't return values:

```plain
rem: No parameters
task SayHello()
    display("Hello!")

rem: With parameters
task Greet with (name)
    display("Hello, " & name & "!")

rem: Calling
SayHello()
Greet("Alice")
```

### Functions (using / deliver)

Functions compute and return values:

```plain
task Add using (a, b)
    deliver a + b

task IsPositive using (n)
    deliver n > 0

rem: Using return values
var sum = Add(5, 3)           rem: 8
if IsPositive(-5)
    display("Positive!")
```

### Parameter Rules

- Parameters declared with `with` or `using` are **immutable** — you cannot modify them inside the task
- To work with a modified version, copy to a local variable first
- Tasks can be defined in any order in the file

---

## Error Handling

### Attempt / Handle / Ensure

```plain
attempt
    rem: Code that might fail
    var result = risky_operation()
    display(result)
handle
    rem: Runs if an error occurs
    display("Something went wrong!")
ensure
    rem: Always runs (cleanup)
    display("Done.")
```

### Abort

Signal custom errors with `abort`:

```plain
task ValidateAge using (age)
    if age < 0
        abort "Age cannot be negative"
    if age > 150
        abort "Age seems unrealistic"
    deliver age
```

Errors from `abort` are caught by `handle` blocks in the calling code.

---

## Records

### Defining Records

```plain
record Student:
    name as string
    age as integer = 18
    grade as string = "A"
```

### Creating and Using Records

```plain
var s1 = Student(name: "Alice", age: 20, grade: "A")
var s2 = Student(name: "Bob")   rem: age=18, grade="A" (defaults)

display(s1.name)                rem: "Alice"
s2.grade = "B"                  rem: Modify a field
```

### Records in Collections

```plain
var students = [s1, s2]
loop s in students
    display(s.name & ": " & s.grade)
```

---

## Scope Rules

PLAIN has four scope levels:

1. **Global scope** — Variables defined at the top level of a file
2. **Task scope** — Variables defined inside a task
3. **Block scope** — Variables defined inside `if`, `loop`, `attempt`, etc.
4. **Parameter scope** — Parameters passed to tasks

### Key Rules

- **No shadowing** — You cannot create a variable with the same name as one in an outer scope. This prevents accidental mistakes.
- **Parameters are immutable** — You can read but not modify task parameters.
- **Variables are accessible** in the scope where they're declared and all inner scopes.

```plain
var x = 10           rem: Global scope

task Example with (y)
    rem: Can read x (global) and y (parameter)
    var z = x + y    rem: Task scope
    if z > 15
        var w = z    rem: Block scope
        display(w)
    rem: w is not accessible here (block scope ended)
```

---

## Modules and Imports

### Project Structure

```
my_project/
  main.plain              (entry point)
  utils.plain             (utility module)
  math/
    geometry.plain         (math.geometry module)
    statistics.plain       (math.statistics module)
```

### Import Syntax

```plain
use:
    assemblies:
        math                         rem: Import whole directory
    modules:
        math.geometry                rem: Import specific file
    tasks:
        math.statistics.Average      rem: Import specific task
```

### Access Patterns

| Import Level | Access Pattern               |
| ------------ | ---------------------------- |
| Assembly     | `math.geometry.CircleArea()` |
| Module       | `geometry.CircleArea()`      |
| Task         | `CircleArea()`               |

---

## Debugging

### IDE Debugger

The PLAIN IDE includes a visual debugger:

1. **Set breakpoints** — Click in the gutter or press `F9`
2. **Start debugging** — Press `F6`
3. **Step through** — `F10` (step over), `F11` (step into)
4. **Continue** — `F8` to run to the next breakpoint
5. **Inspect** — The debug panel shows current variables and their values

### Command-Line Debugging

```bash
go run ./cmd/plain/ --debug myprogram.plain
go run ./cmd/plain/ --debug myprogram.plain --breakpoints=5,10,15
```

---

## Best Practices

### Naming Conventions

- **Variables**: Use type prefixes for clarity: `intCount`, `strName`, `lstItems`
- **Constants**: Use UPPER_CASE: `fxd MAX_SIZE as integer = 100`
- **Tasks**: Use PascalCase: `CalculateAverage`, `DisplayReport`
- **Record types**: Use PascalCase: `record StudentRecord:`

### Code Organization

- Put `task Main()` near the top of your file
- Group related tasks together
- Use `rem:` comments to explain **why**, not just **what**
- Keep tasks short and focused — one task, one job

### Common Patterns

**Accumulating in loops** — always use `total = total + x`:

```plain
var total = 0
loop i from 1 to 10
    total = total + i    rem: Reliable accumulation
```

**Guard clauses** — validate early with `abort`:

```plain
task ProcessAge using (age)
    if age < 0
        abort "Invalid age"
    rem: ... rest of the logic
```

**Parallel lists** — use matching indices for related data:

```plain
var names = ["Alice", "Bob", "Charlie"]
var scores = [95, 87, 92]
loop i from 0 to len(names) - 1
    display(names[i] & ": " & scores[i])
```

---

---

## Advanced Console Output

### Controlling Float Precision

You can control the number of decimal places displayed for floating-point numbers using `set_float_precision(n)`. This affects all subsequent `display()` calls and string conversions.

```plain
set_float_precision(2)      rem: Show 2 decimal places
display(1.0/3.0)            rem: "0.33"

set_float_precision(-1)     rem: Reset to default (remove trailing zeros)
display(1.0/3.0)            rem: "0.3333333333333333"
```

### Writing Without Newlines

The standard `display()` function always prints a newline at the end. For advanced output like progress bars, you can write directly to standard output:

```plain
rem: Open stdout in append mode
var stdout = open("/dev/stdout", "a")

rem: Write without newline
write(stdout, "Loading...")
sleep(1000)
write(stdout, " Done!\n")

close(stdout)
```

### Overwriting Lines (Progress Bars)

Use the carriage return character `chr(13)` to move the cursor back to the start of the line:

```plain
var stdout = open("/dev/stdout", "a")
var total = 100

loop i from 0 to total
    rem: chr(13) moves cursor to start
    var bar = chr(13) & "Progress: " & i & "%"
    write(stdout, bar)
    sleep(50)

write(stdout, "\n")
close(stdout)
```

---

## Interactive TUI Programs

The functions in this section go beyond simple text positioning to give PLAIN programs full control over the terminal: real-time keypress handling, mouse events, alternate screen buffers, and rich text styling. Together they enable genuinely interactive, full-screen terminal applications.

> **Desktop only.** These functions are not available in the web playground. They require a terminal that supports ANSI/VT100 escape codes (Linux, macOS, Windows Terminal).

### The Raw Mode Pattern

The foundation of any interactive TUI is **raw mode**. In normal (cooked) mode, the terminal buffers input and waits for Enter before passing it to your program. In raw mode, every keypress is delivered immediately. The standard pattern is:

```plain
set_raw_mode()
screen_alt()        rem: optional: save current terminal, enter full-screen
cursor_hide()       rem: optional: suppress cursor flicker

rem: ... your interactive loop here ...

cursor_show()
screen_main()       rem: optional: restore original terminal
set_cooked_mode()   rem: ALWAYS restore before exit
```

> Always wrap your TUI loop in an `attempt/ensure` block so `set_cooked_mode()` and `screen_main()` are called even if your program crashes. Leaving the terminal in raw mode makes it unusable until you restart the shell.

```plain
set_raw_mode()
screen_alt()
attempt
    rem: ... TUI loop ...
ensure
    screen_main()
    set_cooked_mode()
```

### Reading Keyboard Input

`get_key()` blocks until the user presses a key and returns a string name. It works for all keys — printable characters, arrow keys, function keys, and control combinations:

```plain
set_raw_mode()
loop
    var key = get_key()
    if key == "q" or key == "Q"
        exit
    if key == "UP"
        display("Arrow up!")
    if key == "ENTER"
        display("Enter pressed")
    if key == "CTRL_C"
        exit
set_cooked_mode()
```

**Common key names:**

| Key | String |
|---|---|
| Arrow keys | `"UP"`, `"DOWN"`, `"LEFT"`, `"RIGHT"` |
| Enter / Return | `"ENTER"` |
| Escape | `"ESCAPE"` |
| Space | `"SPACE"` |
| Tab / Shift+Tab | `"TAB"`, `"SHIFT_TAB"` |
| Backspace | `"BACKSPACE"` |
| Delete / Insert | `"DEL"`, `"INS"` |
| Home / End | `"HOME"`, `"END"` |
| Page Up / Down | `"PGUP"`, `"PGDN"` |
| Function keys | `"F1"` – `"F12"` |
| Ctrl combinations | `"CTRL_A"` – `"CTRL_Z"` |
| Printable keys | `"a"`, `"A"`, `"1"`, `"!"`, etc. |

### Reading Mouse Events

Enable mouse tracking with `mouse_enable()`, then use `get_event()` to receive both keyboard and mouse events as tables:

```plain
set_raw_mode()
mouse_enable()

loop
    var e = get_event()
    if e.type == "key" and e.key == "q"
        exit
    if e.type == "mouse" and e.action == "press"
        text_at(e.x, e.y, "*")     rem: draw a dot where clicked

mouse_disable()
set_cooked_mode()
```

Mouse events provide `action` (`"press"`, `"release"`, `"move"`), `button` (`"left"`, `"middle"`, `"right"`, `"none"`), and coordinates `x`, `y`.

### Screen Management

`screen_alt()` and `screen_main()` let your program take over the entire terminal and then restore it cleanly:

```plain
screen_alt()    rem: saves current terminal content
clear()         rem: now you have a blank canvas
rem: ... draw your UI ...
screen_main()   rem: original terminal is fully restored
```

`screen_size()` returns `[cols, rows]` so you can adapt your layout to the actual terminal dimensions:

```plain
var sz = screen_size()
var midX = sz[0] / 2
var midY = sz[1] / 2
text_at(midX - 5, midY, "Centered!")
```

### Text Attributes and Extended Color

Beyond `text_color()`, you can apply **text attributes** (`text_bold()`, `text_italic()`, `text_underline()`, `text_reverse()`, etc.) and use the **256-color palette** or **24-bit true color**:

```plain
rem: Text attributes
text_bold()
text_underline()
display("Bold underlined")
text_reset()                rem: clears all attributes and colors

rem: 256-color palette
text_color_256(196)         rem: bright red
display("256-color red")
text_reset()

rem: 24-bit true color
text_color_rgb(255, 140, 0) rem: orange
display("True-color orange")
text_reset()
```

`text_reset()` clears all active attributes and colors in one call.

### Example: Keyboard-Driven Menu

```plain
task DrawMenu with (options, selected)
    var i = 0
    loop item in options
        cursor_pos(5, 4 + i)
        if i == selected
            text_reverse()
            text_bold()
            display(v"  {item}  ")
            text_reset()
        else
            display(v"  {item}  ")
        i += 1

task Main()
    var options = ["New File", "Open File", "Save", "Quit"]
    var selected = 0

    set_raw_mode()
    screen_alt()
    cursor_hide()
    attempt
        loop
            clear()
            text_color_rgb(100, 200, 255)
            draw_box(2, 2, 30, len(options) + 4, "File Menu")
            text_reset()
            DrawMenu(options, selected)
            text_dim()
            text_at(2, len(options) + 7, "↑↓ navigate  Enter select  Q quit")
            text_reset()

            var key = get_key()
            if key == "UP" and selected > 0
                selected -= 1
            if key == "DOWN" and selected < len(options) - 1
                selected += 1
            if key == "ENTER" or key == "q" or key == "Q"
                exit
    ensure
        cursor_show()
        screen_main()
        set_cooked_mode()

    display(v"Selected: {options[selected]}")
```

---

## Python ↔ PLAIN Converter

PLAIN includes a bidirectional code converter that translates between Python and PLAIN. This is useful for porting existing Python projects to PLAIN, or for exporting PLAIN code as Python for use in other environments.

### Using the Converter

There are three ways to use the converter:

**1. Command Line (CLI):**

```bash
# Convert a Python file to PLAIN
python3 -m plain_converter py2plain script.py -o script.plain

# Convert a PLAIN file to Python
python3 -m plain_converter plain2py program.plain -o program.py

# Convert to stdout (no -o flag)
python3 -m plain_converter py2plain script.py

# Batch convert a directory
python3 -m plain_converter py2plain src/ -o plain_src/ --recursive

# Dry run (show what would be converted without writing)
python3 -m plain_converter py2plain src/ -o plain_src/ -r --dry-run
```

**2. Graphical Interface (GUI):**

```bash
python3 -m plain_converter --gui
```

This opens a file-picker window where you can select a file, choose the conversion direction, convert, and save the output.

**3. From the IDE:**

Use **Tools → Convert File** (or press `Ctrl+Shift+C`). The IDE auto-detects the file type from the extension (`.plain` → Python, `.py` → PLAIN), converts the current editor content, and opens the result in a new tab.

### What Gets Converted

| Python | PLAIN |
|--------|-------|
| `def func(params)` | `task Func with/using (params)` |
| `return value` | `deliver value` |
| `x = 5` (first use) | `var x = 5` |
| `if/elif/else` | `if` nested inside `else` (PLAIN has no `else if`), or `choose true` with `--prefer-choose` |
| `for i in range(n)` | `loop i from 0 to n-1` |
| `for i in range(10, 0, -1)` | `loop i from 10 to 1 step -1` |
| `for item in list` | `loop item in list` |
| `while cond` | `loop cond` |
| `break` / `continue` | `exit` / `continue` |
| `try/except/finally` | `attempt/handle/ensure` |
| `except Exception as e` | `handle e` (`e` holds the error message) |
| `raise Exception(msg)` | `abort msg` |
| `# comment` | `rem: comment` |
| `"""docstring"""` | `note: ...` |
| `f"Hello {name}"` | `v"Hello {name}"` |
| `str1 + str2` | `str1 & str2` |
| `"Age: " + str(age)` | `"Age: " & age` (going to Python, `str()` is added for you) |
| `x += 1`, `s += "text"` | `x += 1`, `s &= "text"` |
| `x ** 2`, `x // 2` | `x ** 2`, `x // 2` |
| `len(x)` | `len(x)` |
| `isinstance(x, int)` | `is_int(x)` |
| `s[2:5]` | `substring(s, 2, 5)` (strings only) |
| `items[-1]` | `items[len(items) - 1]` |
| `@dataclass class X` | `record X:` |
| `Person(name="Al", age=3)` | `Person(name: "Al", age: 3)` |
| `True/False/None` | `true/false/null` |
| `print(x)`, `plain_display(x)` | `display(x)` |
| `import x` / `from x import y` | `use:` block |
| `time.sleep(0.5)` | `sleep(500)` |
| `if __name__ == "__main__": main()` | *(dropped — PLAIN runs `Main` by itself)* |

### How Differences Between the Languages Are Handled

The two languages disagree in a few places. The converter adjusts the code so the converted program still does the same thing:

- **Grouping.** Parentheses are added or removed so the calculation comes out the same. PLAIN and Python do not rank every operator alike: in PLAIN `not a == b` means `(not a) == b`, `-2 ** 2` is `4`, and `&` is applied after `+`. So PLAIN's `-2 ** 2` becomes `(-2) ** 2` in Python, and Python's `not a == b` becomes `not (a == b)` in PLAIN.
- **Where a variable lives.** A Python variable lasts for the whole function. A PLAIN variable lasts only inside the block (`if`, `loop`, `attempt`) that declares it. When Python code sets a variable inside a block and uses it afterwards, the converter declares it first with `var name = null` just above that block.
- **Changing a top-level variable.** A PLAIN task can assign to a variable declared outside any task. Python needs a `global` line for that, so the converter adds one. A task defined inside another task gets a `nonlocal` line the same way.
- **Printed output.** Python writes `True`, `['red', 'green']`, `85.0` and `None` where PLAIN writes `true`, `[red, green]`, `85` and `null`. So that a converted program prints exactly what the PLAIN program printed, `display(…)` becomes `plain_display(…)`, and values joined with `&` or placed in a `v"…"` string go through `plain_str(…)`. Where the converter can tell that a value is always text or a whole number, which both languages write alike, it uses ordinary `print(…)` and `str(…)`. Converting back to PLAIN removes these again.
- **Constants.** `fxd limit as integer = 10` becomes `LIMIT: Final[int] = 10`, and every use of `limit` is renamed to match.
- **Reserved words.** A name that is a keyword in the other language gets a trailing underscore: PLAIN `var class` becomes `class_`, and Python `step` becomes `step_`.
- **Error handlers.** `handle "text"` clauses become one `except` block that checks which text the message contains. If no clause matches, the error is raised again, as in PLAIN.
- **Table fields.** `person.age` on a table becomes `person["age"]`.
- **Comments.** A `rem:` at the end of a code line is moved to the line above it. Comments inside a multi-line list or table are dropped.
- **Built-ins Python does not have.** Text graphics (`text_at`, `draw_box`, `text_color`…), keyboard and mouse input (`set_raw_mode`, `get_key`, `get_event`), timers and events, file handles (`open`, `read_line`, `write`…), network and serial I/O, `type_of`, `date` and `set_float_precision` have no one-line Python equivalent. The converter writes a small Python function for each one your program uses, named with a `plain_` prefix (`draw_box(…)` becomes `plain_draw_box(…)`), and places those functions at the top of the converted file between two marker comments. Only the ones you use are included, so the file still runs on its own. Converting that file back to PLAIN removes the block and restores the original names.

### CLI Options

| Option | Description |
|--------|-------------|
| `-o, --output PATH` | Output file or directory |
| `-r, --recursive` | Process directories recursively |
| `-v, --verbose` | Show detailed conversion output |
| `-q, --quiet` | Suppress non-error output |
| `--dry-run` | Show what would be converted |
| `--stats` | Show conversion statistics |
| `--strict` | Fail on unsupported features |
| `--add-type-prefixes` | Add PLAIN type prefixes to variable names |
| `--prefer-choose` | Turn `if/elif` chains of 3 or more branches into `choose true` |
| `--overwrite` | Replace an output file that already exists |
| `--no-warnings` | Hide conversion warnings |
| `--gui` | Launch graphical interface |

### Limitations

Read the warnings the converter prints: each one names something it could not translate and left for you to fix.

**Python → PLAIN**

- **Lambdas and list/dict comprehensions** — Not converted. A `/* UNSUPPORTED */` marker is left in the output with a warning; rewrite these as a task or a loop.
- **Generators/yield, async/await** — Not supported
- **Decorators** (except `@dataclass`) — Dropped
- **Ternaries** (`a if cond else b`) — Not converted cleanly; rewrite as an `if`/`else`
- **Slices** — Become `substring()`, which works on strings only. Slicing a list needs a loop.
- **String repetition** (`"-" * 20`) and **bitwise operators** — PLAIN has neither
- **Several `except` clauses** — PLAIN tells errors apart by message text, not by exception type, so only the first clause is kept
- **Methods and built-ins with no PLAIN equivalent** (for example `.read()` on a file, `sorted()`, `enumerate()`) — Copied as-is with a warning

**PLAIN → Python**

- **Serial functions need pyserial** — A converted program that uses `serial_open()` and the other `serial_…` functions needs the pyserial package (`pip install pyserial`). Every other built-in uses only what comes with Python.
- **Keyboard and mouse input** — `get_key()` and `get_event()` need a real terminal, as they do in PLAIN.
- **Tables print in a different order** — PLAIN does not keep the entries of a table in any particular order; Python keeps them in the order they were added. A whole table shown with `display()` can therefore list its entries differently.
- **Records that use `with`** — Converted as inheritance; check the field order.

The converter handles the most common constructs. Complex or advanced features may require manual adjustment after conversion.

---

## Further Reading

- **[TUTORIAL.md](TUTORIAL.md)** — Step-by-step lessons with exercises
- **[LANGUAGE-REFERENCE.md](LANGUAGE-REFERENCE.md)** — Complete language specification
- **[STDLIB.md](STDLIB.md)** — Every built-in function documented
- **[CURRICULUM.md](CURRICULUM.md)** — Educator's guide for teaching PLAIN

Happy coding with PLAIN! 🎉sc

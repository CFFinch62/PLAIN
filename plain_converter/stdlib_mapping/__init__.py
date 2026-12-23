"""
Standard library mapping between Python and PLAIN.

Provides functions to load and query the mapping files.
"""

import json
from pathlib import Path

_MAPPING_DIR = Path(__file__).parent


def load_python_to_plain() -> dict:
    """Load the Python -> PLAIN stdlib mapping."""
    path = _MAPPING_DIR / "python_to_plain.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_plain_to_python() -> dict:
    """Load the PLAIN -> Python stdlib mapping."""
    path = _MAPPING_DIR / "plain_to_python.json"
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_python_builtin_mapping(func_name: str) -> dict | None:
    """Look up a Python builtin function in the mapping."""
    data = load_python_to_plain()
    return data.get("builtin_functions", {}).get(func_name)


def get_python_method_mapping(method_name: str, obj_type: str = "str") -> dict | None:
    """Look up a Python method in the mapping by type category."""
    data = load_python_to_plain()
    category = f"{obj_type}_methods"
    return data.get(category, {}).get(method_name)


def get_plain_function_mapping(func_name: str) -> dict | None:
    """Look up a PLAIN function across all categories."""
    data = load_plain_to_python()
    # Search across all categories
    for category_name, category in data.items():
        if category_name.startswith("_"):
            continue
        if isinstance(category, dict) and func_name in category:
            entry = category[func_name]
            if isinstance(entry, dict):
                return entry
    return None

# ---------------------------------------------------------------------------
# Runtime helpers (plain_runtime.py)
# ---------------------------------------------------------------------------

RUNTIME_BEGIN = "# ---- PLAIN built-ins (added by the PLAIN converter) ----"
RUNTIME_END = "# ---- end of PLAIN built-ins ----"

_runtime_cache: tuple[dict, dict, list] | None = None


def _load_runtime() -> tuple[dict, dict, list]:
    """Split plain_runtime.py into copyable pieces.

    Returns (imports, units, order):
      imports: module name -> import line
      units:   name -> (source text, names of other units/imports it uses)
      order:   unit names in file order
    """
    global _runtime_cache
    if _runtime_cache is not None:
        return _runtime_cache

    import ast
    source = (_MAPPING_DIR / "plain_runtime.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    imports: dict[str, str] = {}
    nodes: dict[str, ast.AST] = {}
    order: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports[alias.asname or alias.name] = alias.name
        elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            nodes[node.name] = node
            order.append(node.name)
        elif isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            nodes[node.targets[0].id] = node
            order.append(node.targets[0].id)

    units: dict[str, tuple[str, set[str]]] = {}
    for name, node in nodes.items():
        used = {sub.id for sub in ast.walk(node) if isinstance(sub, ast.Name)}
        deps = {u for u in used if u != name and (u in nodes or u in imports)}
        units[name] = (ast.get_source_segment(source, node), deps)

    _runtime_cache = (imports, units, order)
    return _runtime_cache


def runtime_helper_names() -> set[str]:
    """Names of the public helper functions in plain_runtime.py."""
    _, units, _ = _load_runtime()
    return {name for name in units if name.startswith("plain_")}


def build_runtime(names: set[str]) -> tuple[set[str], str]:
    """Source for the given helpers plus everything they depend on.

    Returns (modules to import, source text wrapped in marker comments).
    """
    imports, units, order = _load_runtime()
    needed: set[str] = set()
    modules: set[str] = set()
    pending = [n for n in names if n in units]
    while pending:
        name = pending.pop()
        if name in needed:
            continue
        needed.add(name)
        for dep in units[name][1]:
            if dep in imports:
                modules.add(imports[dep])
            elif dep not in needed:
                pending.append(dep)
    if not needed:
        return set(), ""

    parts = []
    for name in order:
        if name in needed:
            text = units[name][0]
            parts.append(text if text.startswith(("def ", "class ")) else text + "\n")
    body = "\n\n\n".join(p.rstrip("\n") for p in parts)
    return modules, f"{RUNTIME_BEGIN}\n\n{body}\n\n\n{RUNTIME_END}"

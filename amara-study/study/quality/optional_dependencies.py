"""AST checks for Study heavy optional dependency import boundaries."""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

HEAVY_OPTIONAL_IMPORTS = {
    "chromadb",
    "faster_whisper",
    "ffmpeg",
    "paddleocr",
    "py7zr",
    "pytesseract",
    "sentence_transformers",
    "sqlite_vec",
}
SOURCE_SCAN_SKIP_DIRS = {"__pycache__", ".pytest_cache", "cache", "frames", "outputs", "store", "work"}


@dataclass(frozen=True)
class OptionalDependencyBoundaryScan:
    checked_files: int
    issues: list[str]


def scan_optional_dependency_boundaries(study_root: Path) -> OptionalDependencyBoundaryScan:
    python_files = _study_python_files(study_root)
    issues: list[str] = []
    for path in python_files:
        issues.extend(_top_level_heavy_import_issues(path, study_root))
    return OptionalDependencyBoundaryScan(checked_files=len(python_files), issues=issues)


def _study_python_files(study_root: Path) -> list[Path]:
    if not study_root.exists():
        return []
    files: list[Path] = []
    for path in study_root.rglob("*.py"):
        if any(part in SOURCE_SCAN_SKIP_DIRS for part in path.parts):
            continue
        files.append(path)
    return sorted(files)


def _top_level_heavy_import_issues(path: Path, study_root: Path) -> list[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError) as exc:
        return [f"{_relative_source_path(path, study_root)} could not be parsed: {exc}"]
    issues: list[str] = []
    importlib_aliases, import_module_aliases = _dynamic_import_aliases(tree)
    for statement in tree.body:
        for node in _module_scope_nodes(statement):
            module_names = [
                *_imported_root_modules(node),
                *_dynamic_imported_root_modules(
                    node,
                    importlib_aliases=importlib_aliases,
                    import_module_aliases=import_module_aliases,
                ),
            ]
            for module_name in module_names:
                if module_name not in HEAVY_OPTIONAL_IMPORTS:
                    continue
                issues.append(
                    f"{_relative_source_path(path, study_root)} imports "
                    f"{module_name} at module import time"
                )
    return issues


def _module_scope_nodes(node: ast.AST) -> list[ast.AST]:
    nodes = [node]
    if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
        for child in [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults]:
            if child is not None:
                nodes.extend(_module_scope_nodes(child))
        if node.returns is not None:
            nodes.extend(_module_scope_nodes(node.returns))
        return nodes
    if isinstance(node, ast.ClassDef):
        for child in [*node.decorator_list, *node.bases, *(keyword.value for keyword in node.keywords)]:
            nodes.extend(_module_scope_nodes(child))
        return nodes
    if isinstance(node, ast.Lambda):
        for child in [*node.args.defaults, *node.args.kw_defaults]:
            if child is not None:
                nodes.extend(_module_scope_nodes(child))
        return nodes
    for child in ast.iter_child_nodes(node):
        nodes.extend(_module_scope_nodes(child))
    return nodes


def _dynamic_import_aliases(tree: ast.Module) -> tuple[set[str], set[str]]:
    module_scope_nodes = [node for statement in tree.body for node in _module_scope_nodes(statement)]
    importlib_aliases: set[str] = set()
    import_module_aliases: set[str] = set()
    for node in module_scope_nodes:
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name == "importlib" or alias.name.startswith("importlib."):
                    importlib_aliases.add(alias.asname or alias.name.split(".", 1)[0])
        elif isinstance(node, ast.ImportFrom) and node.module == "importlib" and node.level == 0:
            for alias in node.names:
                if alias.name == "import_module":
                    import_module_aliases.add(alias.asname or alias.name)
    for node in module_scope_nodes:
        import_module_aliases.update(_assigned_import_module_aliases(node, importlib_aliases, import_module_aliases))
    return importlib_aliases, import_module_aliases


def _assigned_import_module_aliases(
    node: ast.AST,
    importlib_aliases: set[str],
    import_module_aliases: set[str],
) -> set[str]:
    if isinstance(node, ast.Assign):
        if not _is_import_module_reference(node.value, importlib_aliases, import_module_aliases):
            return set()
        return {target.id for target in node.targets if isinstance(target, ast.Name)}
    if isinstance(node, ast.AnnAssign):
        if not _is_import_module_reference(node.value, importlib_aliases, import_module_aliases):
            return set()
        return {node.target.id} if isinstance(node.target, ast.Name) else set()
    return set()


def _is_import_module_reference(
    node: ast.AST | None,
    importlib_aliases: set[str],
    import_module_aliases: set[str],
) -> bool:
    if isinstance(node, ast.Name):
        return node.id in import_module_aliases
    return (
        isinstance(node, ast.Attribute)
        and node.attr == "import_module"
        and isinstance(node.value, ast.Name)
        and node.value.id in importlib_aliases
    )


def _dynamic_imported_root_modules(
    node: ast.AST,
    *,
    importlib_aliases: set[str],
    import_module_aliases: set[str],
) -> list[str]:
    if not isinstance(node, ast.Call) or not node.args:
        return []
    if not _is_dynamic_import_call(node.func, importlib_aliases, import_module_aliases):
        return []
    module_name = node.args[0]
    if not isinstance(module_name, ast.Constant) or not isinstance(module_name.value, str):
        return []
    return [module_name.value.split(".", 1)[0]]


def _is_dynamic_import_call(
    func: ast.expr,
    importlib_aliases: set[str],
    import_module_aliases: set[str],
) -> bool:
    if isinstance(func, ast.Name):
        return func.id == "__import__" or func.id in import_module_aliases
    return (
        isinstance(func, ast.Attribute)
        and func.attr == "import_module"
        and isinstance(func.value, ast.Name)
        and func.value.id in importlib_aliases
    )


def _imported_root_modules(node: ast.AST) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name.split(".", 1)[0] for alias in node.names]
    if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
        return [node.module.split(".", 1)[0]]
    return []


def _relative_source_path(path: Path, study_root: Path) -> str:
    try:
        return path.relative_to(study_root).as_posix()
    except ValueError:
        return path.as_posix()

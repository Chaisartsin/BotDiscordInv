"""Read-only AST health checks for all first-party Python modules."""

from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
SOURCE_ROOTS = (PROJECT_ROOT / "bot", PROJECT_ROOT / "tools")

# Attributes supplied dynamically by discord.py base classes rather than by
# first-party source assignments.
FRAMEWORK_ATTRIBUTES = {
    "children",
    "add_item",
    "custom_id",
    "disabled",
    "emoji",
    "label",
    "max_values",
    "min_values",
    "options",
    "placeholder",
    "required",
    "remove_item",
    "row",
    "style",
    "timeout",
    "title",
    "value",
    "values",
    "view",
}


@dataclass
class ClassInfo:
    name: str
    path: Path
    line: int
    bases: tuple[str, ...]
    attributes: set[str] = field(default_factory=set)
    loads: list[tuple[str, int]] = field(default_factory=list)


def _base_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    if isinstance(node, ast.Subscript):
        return _base_name(node.value)
    return ""


def _python_paths() -> list[Path]:
    return sorted(
        path
        for root in SOURCE_ROOTS
        for path in root.rglob("*.py")
        if "__pycache__" not in path.parts
    )


def _class_info(path: Path, node: ast.ClassDef) -> ClassInfo:
    info = ClassInfo(
        name=node.name,
        path=path,
        line=node.lineno,
        bases=tuple(filter(None, (_base_name(base) for base in node.bases))),
    )
    info.attributes.update(
        member.name
        for member in node.body
        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
    )
    for member in node.body:
        if isinstance(member, (ast.Assign, ast.AnnAssign)):
            targets = member.targets if isinstance(member, ast.Assign) else [member.target]
            info.attributes.update(
                target.id for target in targets if isinstance(target, ast.Name)
            )
    for candidate in ast.walk(node):
        if not (
            isinstance(candidate, ast.Attribute)
            and isinstance(candidate.value, ast.Name)
            and candidate.value.id == "self"
        ):
            continue
        if isinstance(candidate.ctx, ast.Store):
            info.attributes.add(candidate.attr)
        elif isinstance(candidate.ctx, ast.Load):
            info.loads.append((candidate.attr, candidate.lineno))
    return info


def _inherited_attributes(
    info: ClassInfo,
    classes: dict[str, ClassInfo],
    visiting: set[str] | None = None,
) -> set[str]:
    visiting = set(visiting or ())
    if info.name in visiting:
        return set()
    visiting.add(info.name)
    inherited: set[str] = set()
    for base in info.bases:
        base_info = classes.get(base)
        if base_info is None:
            continue
        inherited.update(base_info.attributes)
        inherited.update(_inherited_attributes(base_info, classes, visiting))
    return inherited


def main() -> int:
    findings: list[str] = []
    trees: dict[Path, ast.Module] = {}
    classes: dict[str, ClassInfo] = {}
    duplicate_classes: set[str] = set()

    for path in _python_paths():
        relative = path.relative_to(PROJECT_ROOT)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(relative))
        except (OSError, SyntaxError, UnicodeError) as exc:
            findings.append(f"ERROR {relative}: could not parse: {exc}")
            continue
        trees[path] = tree
        for node in ast.walk(tree):
            if not isinstance(node, ast.ClassDef):
                continue
            info = _class_info(path, node)
            if info.name in classes:
                duplicate_classes.add(info.name)
            else:
                classes[info.name] = info

    for info in classes.values():
        available = (
            info.attributes
            | _inherited_attributes(info, classes)
            | FRAMEWORK_ATTRIBUTES
        )
        reported: set[tuple[str, int]] = set()
        for attribute, line in info.loads:
            if attribute in available or (attribute, line) in reported:
                continue
            reported.add((attribute, line))
            relative = info.path.relative_to(PROJECT_ROOT)
            findings.append(
                f"ERROR {relative}:{line} {info.name} reads undefined self.{attribute}."
            )

    print("First-party source health audit")
    print(f"Python modules parsed: {len(trees)}")
    print(f"Classes inspected: {len(classes)}")
    if duplicate_classes:
        print(
            "Duplicate class names excluded from cross-module inheritance resolution: "
            + ", ".join(sorted(duplicate_classes))
        )
    print("Findings")
    if findings:
        for finding in findings:
            print(f"  {finding}")
    else:
        print("  No syntax or undefined-instance-attribute errors found.")
    return 1 if any(item.startswith("ERROR") for item in findings) else 0


if __name__ == "__main__":
    raise SystemExit(main())

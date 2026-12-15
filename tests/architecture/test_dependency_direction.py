import ast
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

# Importações permitidas por pacote, além da biblioteca padrão. Toda dependência de terceiros
# nova precisa entrar aqui e em `dependencies` do pyproject do pacote.
ALLOWED_IMPORTS = {
    "sdk": {"harness_sdk"},
    "core": {"harness_core", "harness_sdk"},
}
DECLARED_DEPENDENCIES = {
    "sdk": set(),
    "core": {"harness-sdk"},
}
DYNAMIC_IMPORT_CALLS = {"__import__", "import_module"}


def find_violations(source: str, allowed: set[str]) -> list[str]:
    """Lista importações fora da biblioteca padrão e de `allowed`, inclusive as dinâmicas."""
    violations: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        elif isinstance(node, ast.Call):
            func = node.func
            called = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if called in DYNAMIC_IMPORT_CALLS:
                violations.append(f"importação dinâmica via {called}")
            continue
        else:
            continue

        for name in names:
            root_name = name.split(".", maxsplit=1)[0]
            if root_name not in sys.stdlib_module_names and root_name not in allowed:
                violations.append(f"importa {name}")
    return violations


@pytest.mark.parametrize("package", ["sdk", "core"])
def test_platform_dependency_direction(package: str) -> None:
    files = sorted((ROOT / package / "src").rglob("*.py"))
    assert files, f"nenhum arquivo analisado em {package}/src"

    for path in files:
        violations = find_violations(path.read_text(encoding="utf-8"), ALLOWED_IMPORTS[package])
        assert not violations, f"{path.relative_to(ROOT)}: {violations}"


@pytest.mark.parametrize("package", ["sdk", "core"])
def test_declared_dependencies_match_allowed_direction(package: str) -> None:
    metadata = tomllib.loads((ROOT / package / "pyproject.toml").read_text(encoding="utf-8"))
    declared = {
        requirement.split(">", 1)[0].split("=", 1)[0].split("<", 1)[0].strip()
        for requirement in metadata["project"].get("dependencies", [])
    }
    assert declared == DECLARED_DEPENDENCIES[package]


@pytest.mark.parametrize(
    ("source", "allowed", "expected"),
    [
        ("import harness_sdk.contracts\nimport os", {"harness_sdk"}, []),
        ("from . import sibling", {"harness_sdk"}, []),
        ("import harness_core", {"harness_sdk"}, ["importa harness_core"]),
        ("import features.rag", {"harness_core"}, ["importa features.rag"]),
        ("import requests", {"harness_sdk"}, ["importa requests"]),
        ("from adaptive_x import y", {"harness_sdk"}, ["importa adaptive_x"]),
        ("def f():\n    import yaml", {"harness_sdk"}, ["importa yaml"]),
        ("__import__('features')", {"harness_sdk"}, ["importação dinâmica via __import__"]),
        (
            "import importlib\nimportlib.import_module('x')",
            {"harness_sdk"},
            ["importação dinâmica via import_module"],
        ),
    ],
)
def test_checker_detects_forbidden_imports(
    source: str, allowed: set[str], expected: list[str]
) -> None:
    assert find_violations(source, allowed) == expected

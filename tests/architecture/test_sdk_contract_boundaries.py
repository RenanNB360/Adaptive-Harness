import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

FORBIDDEN_FRAMEWORKS = {
    "anthropic",
    "autogen",
    "crewai",
    "haystack",
    "langchain",
    "langchain_core",
    "langgraph",
    "litellm",
    "llama_index",
    "openai",
    "pydantic_ai",
    "semantic_kernel",
}


def forbidden_framework_imports(source: str) -> list[str]:
    """Lista importações de frameworks de IA ou de agentes, de qualquer forma e profundidade."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            names = [node.module]
        else:
            continue
        found.extend(
            name for name in names if name.split(".", maxsplit=1)[0] in FORBIDDEN_FRAMEWORKS
        )
    return found


def public_classes(source: str) -> set[str]:
    return {
        node.name
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_")
    }


def python_files(package: str) -> list[Path]:
    return sorted((ROOT / package / "src").rglob("*.py"))


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("import os\nimport json", []),
        ("import openai", ["openai"]),
        ("from langchain.agents import AgentExecutor", ["langchain.agents"]),
        ("def f():\n    import litellm", ["litellm"]),
        ("from anthropic import Anthropic", ["anthropic"]),
        ("from . import openai", []),
    ],
)
def test_framework_detector_flags_ai_framework_imports(source: str, expected: list[str]) -> None:
    assert forbidden_framework_imports(source) == expected


@pytest.mark.parametrize("package", ["sdk", "core"])
def test_packages_do_not_import_ai_frameworks(package: str) -> None:
    files = python_files(package)
    assert files, f"nenhum arquivo analisado em {package}/src"

    for path in files:
        found = forbidden_framework_imports(path.read_text(encoding="utf-8"))
        assert not found, f"{path.relative_to(ROOT)} importa {found}"


def test_class_collector_ignores_private_names_and_finds_nested_ones() -> None:
    source = "class A:\n    class B: ...\nclass _Hidden: ...\n"

    assert public_classes(source) == {"A", "B"}


def test_core_does_not_redefine_public_sdk_classes() -> None:
    sdk_classes: set[str] = set()
    for path in python_files("sdk"):
        sdk_classes |= public_classes(path.read_text(encoding="utf-8"))
    assert {"ModuleDescriptor", "CapabilityDescriptor", "StructuredError"} <= sdk_classes

    for path in python_files("core"):
        copied = public_classes(path.read_text(encoding="utf-8")) & sdk_classes
        assert not copied, f"{path.relative_to(ROOT)} copia classes do SDK: {sorted(copied)}"

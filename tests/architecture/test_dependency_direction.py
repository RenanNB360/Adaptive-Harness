import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.mark.parametrize(
    ("package", "allowed"),
    [
        ("sdk", {"harness_sdk"}),
        ("core", {"harness_core", "harness_sdk"}),
    ],
)
def test_platform_dependency_direction(package: str, allowed: set[str]) -> None:
    for path in (ROOT / package / "src").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            else:
                continue

            for name in names:
                root_name = name.split(".", maxsplit=1)[0]
                if root_name.startswith("harness_") or root_name == "features":
                    assert root_name in allowed, f"{path.relative_to(ROOT)} importa {name}"

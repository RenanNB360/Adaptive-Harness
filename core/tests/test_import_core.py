from importlib import import_module


def test_import_core() -> None:
    assert import_module("harness_core").__name__ == "harness_core"

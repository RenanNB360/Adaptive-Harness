from importlib import import_module


def test_import_sdk() -> None:
    assert import_module("harness_sdk").__name__ == "harness_sdk"

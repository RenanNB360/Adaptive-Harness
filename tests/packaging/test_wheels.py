"""Constrói os wheels de SDK e Core e verifica conteúdo, metadados e instalação isolada."""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PACKAGES = {"sdk": "harness_sdk", "core": "harness_core"}


def run(*command: str | Path, cwd: Path | None = None) -> str:
    result = subprocess.run(
        [str(part) for part in command],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"{command}\n{result.stdout}\n{result.stderr}"
    return result.stdout


@pytest.fixture(scope="module")
def wheels(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    uv = shutil.which("uv")
    assert uv, "uv é necessário para construir os wheels"
    out_dir = tmp_path_factory.mktemp("wheels")
    for package in PACKAGES:
        # Sem isolamento: usa o setuptools fixado no lock e não acessa a rede.
        run(uv, "build", "--wheel", "--no-build-isolation", "--out-dir", out_dir, ROOT / package)
    return {package: next(out_dir.glob(f"{module}-*.whl")) for package, module in PACKAGES.items()}


def wheel_files(wheel: Path) -> set[str]:
    with zipfile.ZipFile(wheel) as archive:
        return set(archive.namelist())


@pytest.mark.parametrize("package", PACKAGES)
def test_wheel_contains_every_source_file(package: str, wheels: dict[str, Path]) -> None:
    module = PACKAGES[package]
    source_dir = ROOT / package / "src" / module
    expected = {
        f"{module}/{path.relative_to(source_dir).as_posix()}"
        for path in source_dir.rglob("*")
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc"
    }
    assert {f"{module}/__init__.py", f"{module}/py.typed"} <= expected
    assert expected <= wheel_files(wheels[package])


@pytest.mark.parametrize("package", PACKAGES)
def test_wheel_excludes_tests_and_has_license_metadata(
    package: str, wheels: dict[str, Path]
) -> None:
    files = wheel_files(wheels[package])
    assert not [name for name in files if "tests" in Path(name).parts]
    metadata_name = next(name for name in files if name.endswith(".dist-info/METADATA"))
    with zipfile.ZipFile(wheels[package]) as archive:
        metadata = archive.read(metadata_name).decode()
    assert "Requires-Python: >=3.12" in metadata
    assert "PolyForm-Noncommercial-1.0.0" in metadata


def test_core_wheel_declares_sdk_dependency(wheels: dict[str, Path]) -> None:
    with zipfile.ZipFile(wheels["core"]) as archive:
        name = next(n for n in archive.namelist() if n.endswith(".dist-info/METADATA"))
        assert "Requires-Dist: harness-sdk" in archive.read(name).decode()


def test_wheels_install_and_import_in_a_clean_environment(
    wheels: dict[str, Path], tmp_path: Path
) -> None:
    uv = shutil.which("uv")
    assert uv
    venv = tmp_path / "venv"
    run(uv, "venv", "--python", sys.executable, venv)
    python = venv / "bin" / "python"
    run(
        uv, "pip", "install", "--offline", "--no-index", "--python", python,
        *wheels.values(),
    )  # fmt: skip

    probe = (
        "import harness_core, harness_sdk, importlib.resources as r;"
        "print(harness_core.__file__);print(harness_sdk.__file__);"
        "print(r.files('harness_sdk').joinpath('py.typed').is_file());"
        "print(r.files('harness_core').joinpath('py.typed').is_file())"
    )
    work_dir = tmp_path / "elsewhere"
    work_dir.mkdir()
    output = run(python, "-I", "-c", probe, cwd=work_dir).splitlines()
    assert all(str(venv) in line for line in output[:2])
    assert not any(str(ROOT / "sdk") in line or str(ROOT / "core") in line for line in output[:2])
    assert output[2:] == ["True", "True"]

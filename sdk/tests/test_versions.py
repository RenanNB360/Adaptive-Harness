import dataclasses

import pytest
from harness_sdk.errors import InvalidInputError
from harness_sdk.models.versions import Version, VersionConstraint


def test_version_parses_and_prints_canonically() -> None:
    version = Version.parse("0.2.10")

    assert (version.major, version.minor, version.patch) == (0, 2, 10)
    assert str(version) == "0.2.10"


@pytest.mark.parametrize(
    "text",
    [
        "",
        "1",
        "1.2",
        "01.2.3",
        "1.02.3",
        "1.2.3.4",
        "a.b.c",
        "-1.0.0",
        "1.2.3-beta",
        " 1.2.3",
        "1.2.3\n",
    ],
)
def test_invalid_version_text_is_rejected(text: str) -> None:
    with pytest.raises(InvalidInputError):
        Version.parse(text)


@pytest.mark.parametrize("args", [(-1, 0, 0), (0, -1, 0), (0, 0, -1), (True, 0, 0), ("1", 0, 0)])
def test_invalid_version_numbers_are_rejected(args: tuple[object, object, object]) -> None:
    with pytest.raises(InvalidInputError):
        Version(*args)  # type: ignore[arg-type]


def test_versions_compare_numerically_not_textually() -> None:
    assert Version(1, 2, 3) < Version(1, 10, 0)
    assert Version(1, 9, 9) < Version(2, 0, 0)
    assert Version(0, 2, 0) == Version.parse("0.2.0")
    assert sorted([Version(1, 10, 0), Version(1, 2, 0), Version(0, 9, 9)]) == [
        Version(0, 9, 9),
        Version(1, 2, 0),
        Version(1, 10, 0),
    ]


def test_version_is_immutable_and_hashable() -> None:
    version = Version(1, 0, 0)

    with pytest.raises(dataclasses.FrozenInstanceError):
        version.major = 2  # type: ignore[misc]
    assert len({version, Version(1, 0, 0)}) == 1


@pytest.mark.parametrize(
    ("constraint", "accepted", "rejected"),
    [
        (">=1,<2", ["1.0.0", "1.9.9"], ["0.9.9", "2.0.0", "2.1.0"]),
        (">=0.2,<0.3", ["0.2.0", "0.2.9"], ["0.1.9", "0.3.0"]),
        ("==1.2.3", ["1.2.3"], ["1.2.2", "1.2.4"]),
        (">1", ["1.0.1", "2.0.0"], ["1.0.0", "0.9.0"]),
        ("<=2.0.0", ["2.0.0", "0.1.0"], ["2.0.1"]),
        (">=1.2.3, <2", ["1.2.3", "1.5.0"], ["1.2.2", "2.0.0"]),
    ],
)
def test_constraint_membership(constraint: str, accepted: list[str], rejected: list[str]) -> None:
    parsed = VersionConstraint.parse(constraint)

    assert all(parsed.contains(Version.parse(text)) for text in accepted)
    assert not any(parsed.contains(Version.parse(text)) for text in rejected)


def test_constraint_prints_canonically_and_compares_by_meaning() -> None:
    constraint = VersionConstraint.parse(">=1, <2")

    assert str(constraint) == ">=1.0.0,<2.0.0"
    assert constraint == VersionConstraint.parse(">=1.0.0,<2.0.0")
    assert VersionConstraint.parse(str(constraint)) == constraint


def test_contradictory_constraint_is_valid_but_matches_nothing() -> None:
    constraint = VersionConstraint.parse(">=2,<1")

    assert not constraint.contains(Version(1, 5, 0))


@pytest.mark.parametrize(
    "text",
    [
        "",
        ",",
        ">=",
        "~1",
        "=1",
        ">=1,,<2",
        ">=1,",
        "1.0",
        ">=a",
        ">= 1",
        ">=1.2.3.4",
        ">=" + "1" * 70,
    ],
)
def test_invalid_constraint_text_is_rejected(text: str) -> None:
    with pytest.raises(InvalidInputError):
        VersionConstraint.parse(text)


def test_constraint_requires_at_least_one_clause() -> None:
    with pytest.raises(InvalidInputError):
        VersionConstraint(())
    with pytest.raises(InvalidInputError):
        VersionConstraint(("não é uma cláusula",))  # type: ignore[arg-type]


def test_version_components_are_bounded_instead_of_leaking_value_errors() -> None:
    limit = 2**31 - 1

    assert str(Version(limit, 0, 0)) == "2147483647.0.0"
    with pytest.raises(InvalidInputError):
        Version(limit + 1, 0, 0)
    with pytest.raises(InvalidInputError):
        Version(10**5000, 0, 0)
    with pytest.raises(InvalidInputError):
        Version.parse("1" * 5000 + ".0.0")
    with pytest.raises(InvalidInputError):
        VersionConstraint.parse(">=" + "1" * 5000)

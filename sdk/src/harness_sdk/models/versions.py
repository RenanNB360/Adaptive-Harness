"""Versões semânticas simples e restrições de versão, só com a biblioteca padrão."""

import re
from dataclasses import dataclass
from enum import StrEnum

from harness_sdk.errors import reject

_NUMBER = r"(0|[1-9][0-9]*)"
_FULL = re.compile(rf"{_NUMBER}\.{_NUMBER}\.{_NUMBER}")
_PARTIAL = re.compile(rf"{_NUMBER}(\.{_NUMBER})?(\.{_NUMBER})?")
_CLAUSE = re.compile(r"(>=|<=|==|>|<)([0-9.]+)")
_MAX_CONSTRAINT_LENGTH = 64
_MAX_VERSION_TEXT_LENGTH = 32
MAX_VERSION_COMPONENT = 2**31 - 1


@dataclass(frozen=True, order=True)
class Version:
    """Versão `MAJOR.MINOR.PATCH`, comparável numericamente. Sem pré-lançamento."""

    major: int
    minor: int
    patch: int

    def __post_init__(self) -> None:
        for number in (self.major, self.minor, self.patch):
            if (
                isinstance(number, bool)
                or not isinstance(number, int)
                or not 0 <= number <= MAX_VERSION_COMPONENT
            ):
                raise reject("version")

    @classmethod
    def parse(cls, text: str) -> "Version":
        match = (
            _FULL.fullmatch(text)
            if isinstance(text, str) and len(text) <= _MAX_VERSION_TEXT_LENGTH
            else None
        )
        if match is None:
            raise reject("version")
        return cls(int(match.group(1)), int(match.group(2)), int(match.group(3)))

    def __str__(self) -> str:
        return f"{self.major}.{self.minor}.{self.patch}"


class ComparisonOperator(StrEnum):
    GREATER_OR_EQUAL = ">="
    GREATER = ">"
    LESS_OR_EQUAL = "<="
    LESS = "<"
    EQUAL = "=="


@dataclass(frozen=True)
class VersionClause:
    operator: ComparisonOperator
    version: Version

    def __post_init__(self) -> None:
        if not isinstance(self.operator, ComparisonOperator) or not isinstance(
            self.version, Version
        ):
            raise reject("version_constraint")

    def matches(self, candidate: Version) -> bool:
        match self.operator:
            case ComparisonOperator.GREATER_OR_EQUAL:
                return candidate >= self.version
            case ComparisonOperator.GREATER:
                return candidate > self.version
            case ComparisonOperator.LESS_OR_EQUAL:
                return candidate <= self.version
            case ComparisonOperator.LESS:
                return candidate < self.version
            case ComparisonOperator.EQUAL:
                return candidate == self.version

    def __str__(self) -> str:
        return f"{self.operator.value}{self.version}"


@dataclass(frozen=True)
class VersionConstraint:
    """Conjunto de cláusulas combinadas por E, por exemplo `>=1,<2`."""

    clauses: tuple[VersionClause, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.clauses, tuple)
            or not self.clauses
            or not all(isinstance(clause, VersionClause) for clause in self.clauses)
        ):
            raise reject("version_constraint")

    @classmethod
    def parse(cls, text: str) -> "VersionConstraint":
        if not isinstance(text, str) or len(text) > _MAX_CONSTRAINT_LENGTH:
            raise reject("version_constraint")
        clauses = []
        for raw in text.split(","):
            clause = _CLAUSE.fullmatch(raw.strip())
            partial = _PARTIAL.fullmatch(clause.group(2)) if clause else None
            if clause is None or partial is None:
                raise reject("version_constraint")
            version = Version(
                int(partial.group(1)),
                int(partial.group(3) or 0),
                int(partial.group(5) or 0),
            )
            clauses.append(VersionClause(ComparisonOperator(clause.group(1)), version))
        return cls(tuple(clauses))

    def contains(self, candidate: Version) -> bool:
        return all(clause.matches(candidate) for clause in self.clauses)

    def __str__(self) -> str:
        return ",".join(str(clause) for clause in self.clauses)

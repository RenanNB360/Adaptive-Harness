"""Códigos de erro estáveis, exceções tipadas e o erro estruturado validado (ADR 0004 e 0005)."""

import json
import math
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import ClassVar, cast

MAX_MESSAGE_LENGTH = 2048
MAX_DETAILS_ENTRIES = 20
MAX_DETAILS_KEY_LENGTH = 64
MAX_DETAILS_TEXT_LENGTH = 1024
MAX_ERROR_BYTES = 16 * 1024

type DetailValue = str | int | float | bool


class ErrorCode(StrEnum):
    """Códigos estáveis de erro. Os valores textuais não mudam sem nova versão do contrato."""

    INVALID_INPUT = "INVALID_INPUT"
    CAPABILITY_NOT_FOUND = "CAPABILITY_NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    VERSION_MISMATCH = "VERSION_MISMATCH"
    DEADLINE_EXCEEDED = "DEADLINE_EXCEEDED"
    BUDGET_EXCEEDED = "BUDGET_EXCEEDED"
    CONFLICT = "CONFLICT"
    INTERNAL_ERROR = "INTERNAL_ERROR"


class HarnessError(Exception):
    """Base das exceções tipadas.

    O `diagnostic` serve só à observabilidade: não é validado contra os limites e nunca é
    repassado ao modelo. Construir uma exceção nunca falha. O `StructuredError` final é
    construído pelo Gateway de Invocação.
    """

    code: ClassVar[ErrorCode] = ErrorCode.INTERNAL_ERROR

    def __init__(self, diagnostic: str = "") -> None:
        super().__init__(diagnostic)
        self.diagnostic = diagnostic


class InvalidInputError(HarnessError):
    code = ErrorCode.INVALID_INPUT


class CapabilityNotFoundError(HarnessError):
    code = ErrorCode.CAPABILITY_NOT_FOUND


class UnavailableError(HarnessError):
    code = ErrorCode.UNAVAILABLE


class PermissionDeniedError(HarnessError):
    code = ErrorCode.PERMISSION_DENIED


class VersionMismatchError(HarnessError):
    code = ErrorCode.VERSION_MISMATCH


class DeadlineExceededError(HarnessError):
    code = ErrorCode.DEADLINE_EXCEEDED


class BudgetExceededError(HarnessError):
    code = ErrorCode.BUDGET_EXCEEDED


class ConflictError(HarnessError):
    code = ErrorCode.CONFLICT


class InternalError(HarnessError):
    code = ErrorCode.INTERNAL_ERROR


def reject(field_name: str) -> InvalidInputError:
    """Erro de rejeição com mensagem fixa e curta, que nunca repete o valor recusado."""
    return InvalidInputError(f"Campo inválido: {field_name}.")


def _validated_details(details: object) -> dict[str, DetailValue]:
    if not isinstance(details, Mapping) or len(details) > MAX_DETAILS_ENTRIES:
        raise reject("details")
    checked: dict[str, DetailValue] = {}
    for key, value in details.items():
        if not isinstance(key, str) or not 1 <= len(key) <= MAX_DETAILS_KEY_LENGTH:
            raise reject("details")
        if isinstance(value, str):
            if len(value) > MAX_DETAILS_TEXT_LENGTH:
                raise reject("details")
        elif isinstance(value, float):
            if not math.isfinite(value):
                raise reject("details")
        elif not isinstance(value, bool | int):
            raise reject("details")
        checked[key] = value
    return checked


@dataclass(frozen=True)
class StructuredError:
    """Erro validado entregue ao modelo e ao Core. Só o Gateway o constrói."""

    code: ErrorCode
    message: str
    retryable: bool
    details: Mapping[str, DetailValue] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.code, ErrorCode):
            raise reject("code")
        if not isinstance(self.message, str) or not 1 <= len(self.message) <= MAX_MESSAGE_LENGTH:
            raise reject("message")
        if not isinstance(self.retryable, bool):
            raise reject("retryable")
        object.__setattr__(self, "details", MappingProxyType(_validated_details(self.details)))
        try:
            size = len(json.dumps(self.to_dict(), ensure_ascii=False).encode("utf-8"))
        except (UnicodeEncodeError, ValueError):
            raise reject("error") from None
        if size > MAX_ERROR_BYTES:
            raise reject("error")

    def to_dict(self) -> dict[str, object]:
        return {
            "code": self.code.value,
            "message": self.message,
            "retryable": self.retryable,
            "details": dict(self.details),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "StructuredError":
        if not isinstance(data, Mapping):
            raise reject("error")
        if (
            not {"code", "message", "retryable"}
            <= data.keys()
            <= {
                "code",
                "message",
                "retryable",
                "details",
            }
        ):
            raise reject("error")
        try:
            code = ErrorCode(cast(str, data["code"]))
        except ValueError:
            raise reject("code") from None
        return cls(
            code=code,
            message=cast(str, data["message"]),
            retryable=cast(bool, data["retryable"]),
            details=cast(Mapping[str, DetailValue], data.get("details", {})),
        )

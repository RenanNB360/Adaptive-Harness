"""Contrato de ciclo de vida de um módulo (CONSOL 5.1)."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, runtime_checkable

from harness_sdk._validation import JsonValue, enum_member, instance_of, mapping_with_keys
from harness_sdk.errors import reject
from harness_sdk.models.descriptors import CapabilityDescriptor

MAX_DETAIL_LENGTH = 256


class HealthStatus(StrEnum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


@dataclass(frozen=True)
class HealthReport:
    status: HealthStatus
    detail: str = ""

    def __post_init__(self) -> None:
        instance_of(self.status, HealthStatus, "status")
        if not isinstance(self.detail, str) or len(self.detail) > MAX_DETAIL_LENGTH:
            raise reject("detail")

    def to_dict(self) -> dict[str, object]:
        return {"status": self.status.value, "detail": self.detail}

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "HealthReport":
        values = mapping_with_keys(
            data, required=frozenset({"status"}), optional=frozenset({"detail"})
        )
        return cls(
            status=enum_member(HealthStatus, values["status"], "status"),
            detail=values.get("detail", ""),  # type: ignore[arg-type]
        )


@runtime_checkable
class ModuleLifecycle(Protocol):
    """Implementado pelos módulos. O Core gerencia a ordem de inicialização e de parada."""

    def initialize(self, config: Mapping[str, JsonValue]) -> None: ...

    def health(self) -> HealthReport: ...

    def shutdown(self) -> None: ...

    def describe_capabilities(self) -> tuple[CapabilityDescriptor, ...]: ...

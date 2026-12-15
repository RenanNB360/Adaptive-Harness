"""Envelope de entrada e saída de uma invocação (CONSOL 5.4).

Identidade, tenant e permissões não fazem parte do envelope: chegam por canal confiável.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from types import MappingProxyType
from typing import Any

from harness_sdk._validation import (
    JsonValue,
    enum_member,
    frozen_mapping,
    instance_of,
    mapping_with_keys,
    text,
    thaw_json,
)
from harness_sdk.errors import StructuredError, reject
from harness_sdk.models.identifiers import CapabilityId, ContractId


class InvocationStatus(StrEnum):
    OK = "ok"
    ERROR = "error"


@dataclass(frozen=True)
class InvocationRequest:
    run_id: str
    invocation_id: str
    capability_id: CapabilityId
    contract_version: ContractId
    input: Mapping[str, JsonValue] = field(default_factory=dict)
    tool_call_id: str | None = None
    deadline: datetime | None = None
    idempotency_key: str | None = None
    trace_context: Mapping[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        text(self.run_id, "run_id")
        text(self.invocation_id, "invocation_id")
        instance_of(self.capability_id, CapabilityId, "capability_id")
        instance_of(self.contract_version, ContractId, "contract_version")
        object.__setattr__(self, "input", frozen_mapping(self.input, "input"))
        if self.tool_call_id is not None:
            text(self.tool_call_id, "tool_call_id")
        if self.idempotency_key is not None:
            text(self.idempotency_key, "idempotency_key")
        if self.deadline is not None and (
            not isinstance(self.deadline, datetime) or self.deadline.utcoffset() is None
        ):
            raise reject("deadline")
        if not isinstance(self.trace_context, Mapping):
            raise reject("trace_context")
        for key, value in self.trace_context.items():
            text(key, "trace_context")
            text(value, "trace_context")
        object.__setattr__(self, "trace_context", MappingProxyType(dict(self.trace_context)))

    def to_dict(self) -> dict[str, object]:
        return {
            "run_id": self.run_id,
            "invocation_id": self.invocation_id,
            "capability_id": self.capability_id.value,
            "contract_version": self.contract_version.value,
            "input": thaw_json(self.input),
            "tool_call_id": self.tool_call_id,
            "deadline": self.deadline.isoformat() if self.deadline else None,
            "idempotency_key": self.idempotency_key,
            "trace_context": dict(self.trace_context),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "InvocationRequest":
        values = mapping_with_keys(
            data,
            required=frozenset({"run_id", "invocation_id", "capability_id", "contract_version"}),
            optional=frozenset(
                {"input", "tool_call_id", "deadline", "idempotency_key", "trace_context"}
            ),
        )
        arguments: dict[str, Any] = {
            "run_id": values["run_id"],
            "invocation_id": values["invocation_id"],
            "capability_id": CapabilityId(text(values["capability_id"], "capability_id")),
            "contract_version": ContractId(text(values["contract_version"], "contract_version")),
        }
        for name in ("input", "tool_call_id", "idempotency_key", "trace_context"):
            if name in values:
                arguments[name] = values[name]
        raw_deadline = values.get("deadline")
        if raw_deadline is not None:
            try:
                arguments["deadline"] = datetime.fromisoformat(text(raw_deadline, "deadline"))
            except ValueError:
                raise reject("deadline") from None
        return cls(**arguments)


@dataclass(frozen=True)
class InvocationResponse:
    status: InvocationStatus
    duration_ms: int
    output: Mapping[str, JsonValue] | None = None
    error: StructuredError | None = None
    artifact_refs: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        instance_of(self.status, InvocationStatus, "status")
        if isinstance(self.duration_ms, bool) or not isinstance(self.duration_ms, int):
            raise reject("duration_ms")
        if self.duration_ms < 0:
            raise reject("duration_ms")
        if not isinstance(self.artifact_refs, tuple):
            raise reject("artifact_refs")
        for reference in self.artifact_refs:
            text(reference, "artifact_refs")
        if self.error is not None:
            instance_of(self.error, StructuredError, "error")
        if self.output is not None:
            object.__setattr__(self, "output", frozen_mapping(self.output, "output"))
        if self.status is InvocationStatus.OK and (self.output is None or self.error is not None):
            raise reject("status")
        if self.status is InvocationStatus.ERROR and (
            self.error is None or self.output is not None
        ):
            raise reject("status")

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status.value,
            "duration_ms": self.duration_ms,
            "output": None if self.output is None else thaw_json(self.output),
            "error": None if self.error is None else self.error.to_dict(),
            "artifact_refs": list(self.artifact_refs),
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "InvocationResponse":
        values = mapping_with_keys(
            data,
            required=frozenset({"status", "duration_ms"}),
            optional=frozenset({"output", "error", "artifact_refs"}),
        )
        references = values.get("artifact_refs", [])
        if not isinstance(references, list | tuple):
            raise reject("artifact_refs")
        raw_error = values.get("error")
        return cls(
            status=enum_member(InvocationStatus, values["status"], "status"),
            duration_ms=values["duration_ms"],  # type: ignore[arg-type]
            output=values.get("output"),  # type: ignore[arg-type]
            error=None if raw_error is None else StructuredError.from_dict(raw_error),  # type: ignore[arg-type]
            artifact_refs=tuple(references),
        )

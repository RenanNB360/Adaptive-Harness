"""Contrato de política de autorização. A negação por padrão é implementada no Core."""

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol, runtime_checkable

from harness_sdk._validation import enum_member, instance_of, mapping_with_keys
from harness_sdk.errors import ErrorCode, reject
from harness_sdk.models.descriptors import CapabilityDescriptor
from harness_sdk.models.envelope import InvocationRequest

MAX_REASON_LENGTH = 256


class PolicyEffect(StrEnum):
    ALLOW = "allow"
    DENY = "deny"


@dataclass(frozen=True)
class PolicyDecision:
    effect: PolicyEffect
    code: ErrorCode | None = None
    reason: str = ""

    def __post_init__(self) -> None:
        instance_of(self.effect, PolicyEffect, "effect")
        if self.code is not None:
            instance_of(self.code, ErrorCode, "code")
        if (self.effect is PolicyEffect.ALLOW) != (self.code is None):
            raise reject("code")
        if not isinstance(self.reason, str) or len(self.reason) > MAX_REASON_LENGTH:
            raise reject("reason")

    def to_dict(self) -> dict[str, object]:
        return {
            "effect": self.effect.value,
            "code": None if self.code is None else self.code.value,
            "reason": self.reason,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "PolicyDecision":
        values = mapping_with_keys(
            data, required=frozenset({"effect"}), optional=frozenset({"code", "reason"})
        )
        raw_code = values.get("code")
        return cls(
            effect=enum_member(PolicyEffect, values["effect"], "effect"),
            code=None if raw_code is None else enum_member(ErrorCode, raw_code, "code"),
            reason=values.get("reason", ""),  # type: ignore[arg-type]
        )


@runtime_checkable
class Policy(Protocol):
    def authorize(
        self, capability: CapabilityDescriptor, request: InvocationRequest
    ) -> PolicyDecision: ...

"""Descritores imutáveis de módulos, capacidades e dependências (CONSOL 5.2 e 5.3)."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from harness_sdk._validation import (
    JsonValue,
    enum_member,
    flag,
    frozen_mapping,
    instance_of,
    mapping_with_keys,
    positive_int,
    snake_name,
    text,
    thaw_json,
)
from harness_sdk.errors import reject
from harness_sdk.models.identifiers import CapabilityId, ContractId, ModuleId, PermissionId
from harness_sdk.models.versions import Version, VersionConstraint


class CapabilityKind(StrEnum):
    """`tool` pode ser exposta ao modelo; `service` é de uso interno entre módulos."""

    TOOL = "tool"
    SERVICE = "service"


class SideEffect(StrEnum):
    READ_ONLY = "read_only"
    WRITE = "write"


@dataclass(frozen=True)
class DependencyRequirement:
    capability: CapabilityId
    contract: ContractId
    version_constraint: VersionConstraint
    optional: bool = False

    def __post_init__(self) -> None:
        instance_of(self.capability, CapabilityId, "capability")
        instance_of(self.contract, ContractId, "contract")
        instance_of(self.version_constraint, VersionConstraint, "version_constraint")
        flag(self.optional, "optional")

    def to_dict(self) -> dict[str, object]:
        return {
            "capability": self.capability.value,
            "contract": self.contract.value,
            "version_constraint": str(self.version_constraint),
            "optional": self.optional,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "DependencyRequirement":
        values = mapping_with_keys(
            data,
            required=frozenset({"capability", "contract", "version_constraint"}),
            optional=frozenset({"optional"}),
        )
        return cls(
            capability=CapabilityId(text(values["capability"], "capability")),
            contract=ContractId(text(values["contract"], "contract")),
            version_constraint=VersionConstraint.parse(
                text(values["version_constraint"], "version_constraint")
            ),
            optional=flag(values.get("optional", False), "optional"),
        )


@dataclass(frozen=True)
class CapabilityDescriptor:
    id: CapabilityId
    module_id: ModuleId
    contract: ContractId
    description: str
    kind: CapabilityKind
    side_effect: SideEffect
    permission: PermissionId
    scope: tuple[str, ...] = ()
    expose_to_agent: bool = False
    timeout_ms: int | None = None
    input_schema: Mapping[str, JsonValue] = field(default_factory=dict)
    output_schema_ref: str | None = None

    def __post_init__(self) -> None:
        instance_of(self.id, CapabilityId, "id")
        instance_of(self.module_id, ModuleId, "module_id")
        instance_of(self.contract, ContractId, "contract")
        text(self.description, "description")
        instance_of(self.kind, CapabilityKind, "kind")
        instance_of(self.side_effect, SideEffect, "side_effect")
        instance_of(self.permission, PermissionId, "permission")
        if not isinstance(self.scope, tuple):
            raise reject("scope")
        if len({snake_name(key, "scope") for key in self.scope}) != len(self.scope):
            raise reject("scope")
        if flag(self.expose_to_agent, "expose_to_agent") and self.kind is not CapabilityKind.TOOL:
            raise reject("expose_to_agent")
        if self.timeout_ms is not None:
            positive_int(self.timeout_ms, "timeout_ms")
        object.__setattr__(self, "input_schema", frozen_mapping(self.input_schema, "input_schema"))
        if self.output_schema_ref is not None:
            text(self.output_schema_ref, "output_schema_ref")

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id.value,
            "module_id": self.module_id.value,
            "contract": self.contract.value,
            "description": self.description,
            "kind": self.kind.value,
            "side_effect": self.side_effect.value,
            "permission": self.permission.value,
            "scope": list(self.scope),
            "expose_to_agent": self.expose_to_agent,
            "timeout_ms": self.timeout_ms,
            "input_schema": thaw_json(self.input_schema),
            "output_schema_ref": self.output_schema_ref,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "CapabilityDescriptor":
        values = mapping_with_keys(
            data,
            required=frozenset(
                {"id", "module_id", "contract", "description", "kind", "side_effect", "permission"}
            ),
            optional=frozenset(
                {"scope", "expose_to_agent", "timeout_ms", "input_schema", "output_schema_ref"}
            ),
        )
        scope = values.get("scope", ())
        if not isinstance(scope, list | tuple):
            raise reject("scope")
        arguments: dict[str, Any] = {
            "id": CapabilityId(text(values["id"], "id")),
            "module_id": ModuleId(text(values["module_id"], "module_id")),
            "contract": ContractId(text(values["contract"], "contract")),
            "description": values["description"],
            "kind": enum_member(CapabilityKind, values["kind"], "kind"),
            "side_effect": enum_member(SideEffect, values["side_effect"], "side_effect"),
            "permission": PermissionId(text(values["permission"], "permission")),
            "scope": tuple(scope),
        }
        for name in ("expose_to_agent", "timeout_ms", "input_schema", "output_schema_ref"):
            if name in values:
                arguments[name] = values[name]
        return cls(**arguments)


@dataclass(frozen=True)
class ModuleDescriptor:
    id: ModuleId
    version: Version
    display_name: str
    description: str
    category: str
    provides: tuple[CapabilityDescriptor, ...] = ()
    requires: tuple[DependencyRequirement, ...] = ()

    def __post_init__(self) -> None:
        instance_of(self.id, ModuleId, "id")
        instance_of(self.version, Version, "version")
        text(self.display_name, "display_name")
        text(self.description, "description")
        snake_name(self.category, "category")
        if not isinstance(self.provides, tuple) or not isinstance(self.requires, tuple):
            raise reject("provides")
        provided = [instance_of(item, CapabilityDescriptor, "provides") for item in self.provides]
        required = [instance_of(item, DependencyRequirement, "requires") for item in self.requires]
        if len({item.id for item in provided}) != len(provided):
            raise reject("provides")
        if any(item.module_id != self.id for item in provided):
            raise reject("provides")
        if len({item.capability for item in required}) != len(required):
            raise reject("requires")

    def to_dict(self) -> dict[str, object]:
        return {
            "id": self.id.value,
            "version": str(self.version),
            "display_name": self.display_name,
            "description": self.description,
            "category": self.category,
            "provides": [item.to_dict() for item in self.provides],
            "requires": [item.to_dict() for item in self.requires],
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> "ModuleDescriptor":
        values = mapping_with_keys(
            data,
            required=frozenset({"id", "version", "display_name", "description", "category"}),
            optional=frozenset({"provides", "requires"}),
        )
        provides = values.get("provides", [])
        requires = values.get("requires", [])
        if not isinstance(provides, list | tuple) or not isinstance(requires, list | tuple):
            raise reject("provides")
        return cls(
            id=ModuleId(text(values["id"], "id")),
            version=Version.parse(text(values["version"], "version")),
            display_name=text(values["display_name"], "display_name"),
            description=text(values["description"], "description"),
            category=text(values["category"], "category"),
            provides=tuple(CapabilityDescriptor.from_dict(item) for item in provides),
            requires=tuple(DependencyRequirement.from_dict(item) for item in requires),
        )

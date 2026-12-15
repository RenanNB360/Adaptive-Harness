import dataclasses
import json
from typing import Any

import pytest
from harness_sdk.errors import InvalidInputError
from harness_sdk.models.descriptors import (
    CapabilityDescriptor,
    CapabilityKind,
    DependencyRequirement,
    ModuleDescriptor,
    SideEffect,
)
from harness_sdk.models.identifiers import CapabilityId, ContractId, ModuleId, PermissionId
from harness_sdk.models.versions import Version, VersionConstraint

INPUT_SCHEMA = {
    "type": "object",
    "properties": {"query": {"type": "string", "minLength": 1}, "top_k": {"type": "integer"}},
    "required": ["query"],
    "additionalProperties": False,
}


def make_capability(**overrides: Any) -> CapabilityDescriptor:
    values: dict[str, Any] = {
        "id": CapabilityId("knowledge.retrieve"),
        "module_id": ModuleId("retrieval_engine"),
        "contract": ContractId("retrieval.v1"),
        "description": "Pesquisa documentos autorizados.",
        "kind": CapabilityKind.TOOL,
        "side_effect": SideEffect.READ_ONLY,
        "permission": PermissionId("knowledge.read"),
        "scope": ("collection",),
        "expose_to_agent": True,
        "timeout_ms": 5000,
        "input_schema": INPUT_SCHEMA,
        "output_schema_ref": "schemas/retrieval-output.json",
    }
    values.update(overrides)
    return CapabilityDescriptor(**values)


def make_requirement(**overrides: Any) -> DependencyRequirement:
    values: dict[str, Any] = {
        "capability": CapabilityId("vector.upsert"),
        "contract": ContractId("vector-storage.v1"),
        "version_constraint": VersionConstraint.parse(">=1,<2"),
    }
    values.update(overrides)
    return DependencyRequirement(**values)


def make_module(**overrides: Any) -> ModuleDescriptor:
    values: dict[str, Any] = {
        "id": ModuleId("retrieval_engine"),
        "version": Version(0, 2, 0),
        "display_name": "Retrieval Engine",
        "description": "Recupera trechos relevantes de documentos.",
        "category": "knowledge",
        "provides": (make_capability(),),
        "requires": (make_requirement(),),
    }
    values.update(overrides)
    return ModuleDescriptor(**values)


def test_capability_serializes_to_plain_json_and_back() -> None:
    capability = make_capability()

    assert capability.to_dict() == {
        "id": "knowledge.retrieve",
        "module_id": "retrieval_engine",
        "contract": "retrieval.v1",
        "description": "Pesquisa documentos autorizados.",
        "kind": "tool",
        "side_effect": "read_only",
        "permission": "knowledge.read",
        "scope": ["collection"],
        "expose_to_agent": True,
        "timeout_ms": 5000,
        "input_schema": INPUT_SCHEMA,
        "output_schema_ref": "schemas/retrieval-output.json",
    }
    assert (
        CapabilityDescriptor.from_dict(json.loads(json.dumps(capability.to_dict()))) == capability
    )


def test_capability_defaults_when_optional_fields_are_omitted() -> None:
    capability = CapabilityDescriptor.from_dict(
        {
            "id": "documents.ingest",
            "module_id": "document_ingestion",
            "contract": "document-ingestion.v1",
            "description": "Ingere documentos.",
            "kind": "service",
            "side_effect": "write",
            "permission": "documents.ingest",
        }
    )

    assert capability.scope == ()
    assert capability.expose_to_agent is False
    assert capability.timeout_ms is None
    assert dict(capability.input_schema) == {}
    assert capability.output_schema_ref is None


def test_capability_is_deeply_immutable() -> None:
    source = {"type": "object", "properties": {"q": {"type": "string"}}, "required": ["q"]}
    capability = make_capability(input_schema=source)
    source["properties"]["q"]["type"] = "integer"  # type: ignore[index]
    source["required"].append("x")  # type: ignore[attr-defined]

    assert capability.input_schema["properties"]["q"]["type"] == "string"  # type: ignore[index,call-overload]
    assert capability.input_schema["required"] == ("q",)
    with pytest.raises(dataclasses.FrozenInstanceError):
        capability.description = "outra"  # type: ignore[misc]
    with pytest.raises(TypeError):
        capability.input_schema["novo"] = 1  # type: ignore[index]
    with pytest.raises(TypeError):
        capability.input_schema["properties"]["novo"] = 1  # type: ignore[index]


def test_a_service_is_never_exposed_to_the_agent() -> None:
    make_capability(kind=CapabilityKind.SERVICE, expose_to_agent=False)
    with pytest.raises(InvalidInputError):
        make_capability(kind=CapabilityKind.SERVICE, expose_to_agent=True)


@pytest.mark.parametrize(
    "overrides",
    [
        {"description": ""},
        {"description": 5},
        {"timeout_ms": 0},
        {"timeout_ms": -1},
        {"timeout_ms": True},
        {"timeout_ms": "5000"},
        {"scope": ["collection"]},
        {"scope": ("collection", "collection")},
        {"scope": ("Bad Key",)},
        {"scope": ("",)},
        {"expose_to_agent": "sim"},
        {"output_schema_ref": ""},
        {"output_schema_ref": 3},
        {"input_schema": {"valor": {1, 2}}},
        {"input_schema": {"valor": float("nan")}},
        {"input_schema": {1: "chave não textual"}},
        {"input_schema": "não é um mapa"},
        {"id": "knowledge.retrieve"},
        {"module_id": "retrieval_engine"},
        {"contract": "retrieval.v1"},
        {"permission": "knowledge.read"},
        {"kind": "tool"},
        {"side_effect": "read_only"},
    ],
)
def test_invalid_capability_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(InvalidInputError):
        make_capability(**overrides)


def test_deeply_nested_schema_is_rejected() -> None:
    schema: dict[str, Any] = {}
    cursor = schema
    for _ in range(100):
        cursor["a"] = {}
        cursor = cursor["a"]

    with pytest.raises(InvalidInputError):
        make_capability(input_schema=schema)


@pytest.mark.parametrize(
    "data",
    [
        {
            "id": "a.b",
            "module_id": "mod_a",
            "contract": "c.v1",
            "description": "d",
            "kind": "tool",
            "side_effect": "write",
            "permission": "a.b",
            "extra": 1,
        },
        {
            "id": "a.b",
            "module_id": "mod_a",
            "contract": "c.v1",
            "description": "d",
            "kind": "tool",
            "side_effect": "write",
        },
        {
            "id": "a.b",
            "module_id": "mod_a",
            "contract": "c.v1",
            "description": "d",
            "kind": "robot",
            "side_effect": "write",
            "permission": "a.b",
        },
        {
            "id": "a.b",
            "module_id": "mod_a",
            "contract": "c.v1",
            "description": "d",
            "kind": "tool",
            "side_effect": "write",
            "permission": "a.b",
            "scope": "collection",
        },
        "não é um mapa",
    ],
)
def test_capability_from_dict_rejects_unknown_missing_and_invalid_data(data: Any) -> None:
    with pytest.raises(InvalidInputError):
        CapabilityDescriptor.from_dict(data)


def test_requirement_round_trips_and_defaults_to_required() -> None:
    requirement = make_requirement()

    assert requirement.optional is False
    assert requirement.to_dict() == {
        "capability": "vector.upsert",
        "contract": "vector-storage.v1",
        "version_constraint": ">=1.0.0,<2.0.0",
        "optional": False,
    }
    assert DependencyRequirement.from_dict(requirement.to_dict()) == requirement
    assert make_requirement(optional=True).optional is True


@pytest.mark.parametrize(
    "overrides",
    [
        {"capability": "vector.upsert"},
        {"contract": "vector-storage.v1"},
        {"version_constraint": ">=1,<2"},
        {"optional": 1},
    ],
)
def test_invalid_requirement_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(InvalidInputError):
        make_requirement(**overrides)


@pytest.mark.parametrize(
    "data",
    [
        {"capability": "vector.upsert", "contract": "vector-storage.v1"},
        {
            "capability": "vector.upsert",
            "contract": "vector-storage.v1",
            "version_constraint": "1",
            "extra": True,
        },
        {
            "capability": "vector.upsert",
            "contract": "vector-storage.v1",
            "version_constraint": "~1",
        },
    ],
)
def test_requirement_from_dict_rejects_bad_data(data: Any) -> None:
    with pytest.raises(InvalidInputError):
        DependencyRequirement.from_dict(data)


def test_module_round_trips_through_json() -> None:
    module = make_module()
    data = module.to_dict()

    assert data["id"] == "retrieval_engine"
    assert data["version"] == "0.2.0"
    assert data["category"] == "knowledge"
    provides: Any = data["provides"]
    assert [item["id"] for item in provides] == ["knowledge.retrieve"]
    assert ModuleDescriptor.from_dict(json.loads(json.dumps(data))) == module


def test_module_without_capabilities_or_requirements_is_valid() -> None:
    module = make_module(provides=(), requires=())

    assert module.provides == ()
    assert ModuleDescriptor.from_dict(module.to_dict()) == module


def test_module_rejects_duplicate_capability_ids() -> None:
    with pytest.raises(InvalidInputError):
        make_module(provides=(make_capability(), make_capability()))


def test_module_rejects_capability_from_another_module() -> None:
    with pytest.raises(InvalidInputError):
        make_module(provides=(make_capability(module_id=ModuleId("other_module")),))


def test_module_rejects_duplicate_requirements() -> None:
    with pytest.raises(InvalidInputError):
        make_module(requires=(make_requirement(), make_requirement(optional=True)))


@pytest.mark.parametrize(
    "overrides",
    [
        {"display_name": ""},
        {"description": ""},
        {"category": "Has Space"},
        {"category": ""},
        {"provides": [make_capability()]},
        {"provides": ("não é descritor",)},
        {"requires": ("não é requisito",)},
        {"version": "0.2.0"},
        {"id": "retrieval_engine"},
    ],
)
def test_invalid_module_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(InvalidInputError):
        make_module(**overrides)


def test_module_from_dict_rejects_unknown_and_missing_fields() -> None:
    data = make_module().to_dict()

    with pytest.raises(InvalidInputError):
        ModuleDescriptor.from_dict({**data, "entrypoint": "pacote.modulo:register"})
    del data["category"]
    with pytest.raises(InvalidInputError):
        ModuleDescriptor.from_dict(data)


def test_module_from_dict_rejects_non_list_collections() -> None:
    data = make_module().to_dict()

    with pytest.raises(InvalidInputError):
        ModuleDescriptor.from_dict({**data, "provides": "knowledge.retrieve"})
    with pytest.raises(InvalidInputError):
        ModuleDescriptor.from_dict({**data, "requires": {"capability": "x.y"}})

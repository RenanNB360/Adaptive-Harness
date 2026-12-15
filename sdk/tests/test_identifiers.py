import dataclasses

import pytest
from harness_sdk.errors import InvalidInputError
from harness_sdk.models.identifiers import CapabilityId, ContractId, ModuleId, PermissionId


@pytest.mark.parametrize("value", ["document_ingestion", "retrieval_engine", "ab", "a" + "b" * 63])
def test_valid_module_ids(value: str) -> None:
    assert str(ModuleId(value)) == value
    assert ModuleId(value).value == value


@pytest.mark.parametrize(
    "value",
    ["", "a", "A", "Doc", "1abc", "_abc", "has-hyphen", "has.dot", "has space", "a" + "b" * 64, 7],
)
def test_invalid_module_ids(value: object) -> None:
    with pytest.raises(InvalidInputError):
        ModuleId(value)  # type: ignore[arg-type]


@pytest.mark.parametrize("identifier", [CapabilityId, PermissionId])
@pytest.mark.parametrize(
    "value",
    ["knowledge.retrieve", "documents.ingest", "vector.upsert", "a.b.c_d", "x." + "y" * 126],
)
def test_valid_dotted_ids(identifier: type[CapabilityId], value: str) -> None:
    assert identifier(value).value == value


@pytest.mark.parametrize("identifier", [CapabilityId, PermissionId])
@pytest.mark.parametrize(
    "value",
    [
        "",
        "single",
        ".leading",
        "trailing.",
        "double..dot",
        "Upper.case",
        "has-hyphen.x",
        "a." + "b" * 127,
        None,
    ],
)
def test_invalid_dotted_ids(identifier: type[CapabilityId], value: object) -> None:
    with pytest.raises(InvalidInputError):
        identifier(value)  # type: ignore[arg-type]


@pytest.mark.parametrize(
    ("value", "name", "major"),
    [
        ("retrieval.v1", "retrieval", 1),
        ("document-ingestion.v1", "document-ingestion", 1),
        ("vector-storage.v12", "vector-storage", 12),
    ],
)
def test_valid_contract_ids(value: str, name: str, major: int) -> None:
    contract = ContractId(value)

    assert contract.name == name
    assert contract.major == major


@pytest.mark.parametrize(
    "value",
    [
        "",
        "retrieval",
        "retrieval.v0",
        "retrieval.v01",
        "retrieval.1",
        "Retrieval.v1",
        "retrieval.v1.2",
        "a_b.v1",
        "a-.v1",
        "a--b.v1",
        "-a.v1",
    ],
)
def test_invalid_contract_ids(value: str) -> None:
    with pytest.raises(InvalidInputError):
        ContractId(value)


def test_identifiers_are_immutable_comparable_and_hashable() -> None:
    first = ModuleId("document_ingestion")

    with pytest.raises(dataclasses.FrozenInstanceError):
        first.value = "outro"  # type: ignore[misc]
    assert first == ModuleId("document_ingestion")
    assert first != ModuleId("retrieval_engine")
    assert len({first, ModuleId("document_ingestion")}) == 1


def test_different_identifier_kinds_are_never_equal() -> None:
    capability: object = CapabilityId("knowledge.read")
    assert capability != PermissionId("knowledge.read")


def test_rejection_does_not_echo_the_refused_value() -> None:
    with pytest.raises(InvalidInputError) as caught:
        ModuleId("SEGREDO invalido")

    assert "SEGREDO" not in caught.value.diagnostic

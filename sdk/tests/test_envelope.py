import dataclasses
import json
from datetime import UTC, datetime
from typing import Any

import pytest
from harness_sdk.errors import ErrorCode, InvalidInputError, StructuredError
from harness_sdk.models.envelope import InvocationRequest, InvocationResponse, InvocationStatus
from harness_sdk.models.identifiers import CapabilityId, ContractId

DEADLINE = datetime(2026, 12, 15, 12, 30, tzinfo=UTC)


def make_request(**overrides: Any) -> InvocationRequest:
    values: dict[str, Any] = {
        "run_id": "run-1",
        "invocation_id": "inv-1",
        "capability_id": CapabilityId("knowledge.retrieve"),
        "contract_version": ContractId("retrieval.v1"),
        "input": {"query": "contratos", "top_k": 3},
        "tool_call_id": "call-9",
        "deadline": DEADLINE,
        "idempotency_key": "key-1",
        "trace_context": {"traceparent": "00-abc-def-01"},
    }
    values.update(overrides)
    return InvocationRequest(**values)


def make_error() -> StructuredError:
    return StructuredError(ErrorCode.UNAVAILABLE, "O recurso solicitado está indisponível.", True)


def test_request_serializes_to_plain_json_and_back() -> None:
    request = make_request()

    assert request.to_dict() == {
        "run_id": "run-1",
        "invocation_id": "inv-1",
        "capability_id": "knowledge.retrieve",
        "contract_version": "retrieval.v1",
        "input": {"query": "contratos", "top_k": 3},
        "tool_call_id": "call-9",
        "deadline": "2026-12-15T12:30:00+00:00",
        "idempotency_key": "key-1",
        "trace_context": {"traceparent": "00-abc-def-01"},
    }
    assert InvocationRequest.from_dict(json.loads(json.dumps(request.to_dict()))) == request


def test_request_optional_fields_default_to_absent() -> None:
    request = InvocationRequest(
        run_id="r",
        invocation_id="i",
        capability_id=CapabilityId("knowledge.retrieve"),
        contract_version=ContractId("retrieval.v1"),
    )

    assert request.tool_call_id is None
    assert request.deadline is None
    assert request.idempotency_key is None
    assert dict(request.input) == {}
    assert dict(request.trace_context) == {}
    assert InvocationRequest.from_dict(request.to_dict()) == request


def test_request_carries_no_identity_tenant_or_permissions() -> None:
    names = {item.name for item in dataclasses.fields(InvocationRequest)}

    assert names.isdisjoint({"identity", "tenant_id", "tenant", "permissions", "user_id"})


def test_request_is_deeply_immutable() -> None:
    source = {"filters": {"tags": ["a"]}}
    request = make_request(input=source, trace_context={"k": "v"})
    source["filters"]["tags"].append("b")

    assert request.input["filters"]["tags"] == ("a",)  # type: ignore[index,call-overload]
    with pytest.raises(dataclasses.FrozenInstanceError):
        request.run_id = "outro"  # type: ignore[misc]
    with pytest.raises(TypeError):
        request.input["novo"] = 1  # type: ignore[index]
    with pytest.raises(TypeError):
        request.trace_context["novo"] = "x"  # type: ignore[index]


@pytest.mark.parametrize(
    "overrides",
    [
        {"run_id": ""},
        {"run_id": 7},
        {"invocation_id": " "},
        {"tool_call_id": ""},
        {"idempotency_key": ""},
        {"deadline": datetime(2026, 12, 15, 12, 30)},
        {"deadline": "2026-12-15T12:30:00+00:00"},
        {"capability_id": "knowledge.retrieve"},
        {"contract_version": "retrieval.v1"},
        {"input": "não é um mapa"},
        {"input": {"valor": float("inf")}},
        {"trace_context": {"k": 1}},
        {"trace_context": {"": "v"}},
        {"trace_context": "x"},
    ],
)
def test_invalid_request_is_rejected(overrides: dict[str, Any]) -> None:
    with pytest.raises(InvalidInputError):
        make_request(**overrides)


@pytest.mark.parametrize(
    "patch",
    [
        {"extra": 1},
        {"deadline": "ontem"},
        {"deadline": "2026-12-15T12:30:00"},
        {"deadline": 5},
        {"trace_context": ["x"]},
    ],
)
def test_request_from_dict_rejects_bad_data(patch: dict[str, Any]) -> None:
    data = {**make_request().to_dict(), **patch}

    with pytest.raises(InvalidInputError):
        InvocationRequest.from_dict(data)


def test_request_from_dict_rejects_missing_required_fields() -> None:
    data = make_request().to_dict()
    del data["run_id"]

    with pytest.raises(InvalidInputError):
        InvocationRequest.from_dict(data)


def test_successful_response_round_trips() -> None:
    response = InvocationResponse(
        status=InvocationStatus.OK,
        duration_ms=12,
        output={"chunks": [{"id": "c1", "score": 0.9}]},
        artifact_refs=("artifact://r1",),
    )

    assert response.to_dict() == {
        "status": "ok",
        "duration_ms": 12,
        "output": {"chunks": [{"id": "c1", "score": 0.9}]},
        "error": None,
        "artifact_refs": ["artifact://r1"],
    }
    assert InvocationResponse.from_dict(json.loads(json.dumps(response.to_dict()))) == response


def test_error_response_round_trips() -> None:
    response = InvocationResponse(status=InvocationStatus.ERROR, duration_ms=0, error=make_error())

    assert response.to_dict()["error"] == make_error().to_dict()
    assert response.to_dict()["output"] is None
    assert InvocationResponse.from_dict(response.to_dict()) == response


def test_ok_requires_output_and_forbids_error() -> None:
    with pytest.raises(InvalidInputError):
        InvocationResponse(status=InvocationStatus.OK, duration_ms=1)
    with pytest.raises(InvalidInputError):
        InvocationResponse(status=InvocationStatus.OK, duration_ms=1, output={}, error=make_error())


def test_error_requires_error_and_forbids_output() -> None:
    with pytest.raises(InvalidInputError):
        InvocationResponse(status=InvocationStatus.ERROR, duration_ms=1)
    with pytest.raises(InvalidInputError):
        InvocationResponse(
            status=InvocationStatus.ERROR, duration_ms=1, output={}, error=make_error()
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"duration_ms": -1},
        {"duration_ms": True},
        {"duration_ms": 1.5},
        {"status": "ok"},
        {"artifact_refs": ["lista"]},
        {"artifact_refs": ("",)},
        {"error": {"code": "UNAVAILABLE"}},
        {"output": "texto"},
    ],
)
def test_invalid_response_is_rejected(overrides: dict[str, Any]) -> None:
    values: dict[str, Any] = {"status": InvocationStatus.OK, "duration_ms": 1, "output": {}}
    values.update(overrides)

    with pytest.raises(InvalidInputError):
        InvocationResponse(**values)


@pytest.mark.parametrize(
    "patch",
    [
        {"extra": 1},
        {"status": "talvez"},
        {"artifact_refs": "uma"},
        {"error": "falha"},
    ],
)
def test_response_from_dict_rejects_bad_data(patch: dict[str, Any]) -> None:
    ok = InvocationResponse(status=InvocationStatus.OK, duration_ms=1, output={})
    data = {**ok.to_dict(), **patch}

    with pytest.raises(InvalidInputError):
        InvocationResponse.from_dict(data)


def test_response_is_immutable() -> None:
    response = InvocationResponse(status=InvocationStatus.OK, duration_ms=1, output={"a": 1})

    with pytest.raises(dataclasses.FrozenInstanceError):
        response.duration_ms = 2  # type: ignore[misc]
    with pytest.raises(TypeError):
        response.output["b"] = 2  # type: ignore[index]

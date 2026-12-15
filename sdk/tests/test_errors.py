import dataclasses
import json
from collections.abc import Mapping

import pytest
from harness_sdk.errors import (
    BudgetExceededError,
    CapabilityNotFoundError,
    ConflictError,
    DeadlineExceededError,
    ErrorCode,
    HarnessError,
    InternalError,
    InvalidInputError,
    PermissionDeniedError,
    StructuredError,
    UnavailableError,
    VersionMismatchError,
)

STABLE_CODES = [
    "INVALID_INPUT",
    "CAPABILITY_NOT_FOUND",
    "UNAVAILABLE",
    "PERMISSION_DENIED",
    "VERSION_MISMATCH",
    "DEADLINE_EXCEEDED",
    "BUDGET_EXCEEDED",
    "CONFLICT",
    "INTERNAL_ERROR",
]

TYPED_EXCEPTIONS = [
    (InvalidInputError, "INVALID_INPUT"),
    (CapabilityNotFoundError, "CAPABILITY_NOT_FOUND"),
    (UnavailableError, "UNAVAILABLE"),
    (PermissionDeniedError, "PERMISSION_DENIED"),
    (VersionMismatchError, "VERSION_MISMATCH"),
    (DeadlineExceededError, "DEADLINE_EXCEEDED"),
    (BudgetExceededError, "BUDGET_EXCEEDED"),
    (ConflictError, "CONFLICT"),
    (InternalError, "INTERNAL_ERROR"),
]


def make_error(**overrides: object) -> StructuredError:
    values: dict[str, object] = {
        "code": ErrorCode.UNAVAILABLE,
        "message": "O recurso solicitado está indisponível.",
        "retryable": True,
        "details": {"module": "vector_store", "timeout_ms": 5000},
    }
    values.update(overrides)
    return StructuredError(**values)  # type: ignore[arg-type]


def test_error_codes_are_stable() -> None:
    assert {code.name: code.value for code in ErrorCode} == {name: name for name in STABLE_CODES}


@pytest.mark.parametrize(("exception_type", "code"), TYPED_EXCEPTIONS)
def test_typed_exception_fixes_its_code(exception_type: type[HarnessError], code: str) -> None:
    error = exception_type("falha de teste")

    assert isinstance(error, HarnessError)
    assert error.code == code
    assert error.diagnostic == "falha de teste"
    assert str(error) == "falha de teste"


def test_exception_construction_never_validates_the_diagnostic() -> None:
    assert len(UnavailableError("x" * 10_000).diagnostic) == 10_000
    assert UnavailableError().diagnostic == ""


def test_exceptions_do_not_decide_retryability() -> None:
    assert not hasattr(UnavailableError("x"), "retryable")


def test_base_exception_defaults_to_internal_error() -> None:
    assert HarnessError("x").code is ErrorCode.INTERNAL_ERROR


def test_structured_error_serializes_to_plain_json() -> None:
    error = make_error()

    assert error.to_dict() == {
        "code": "UNAVAILABLE",
        "message": "O recurso solicitado está indisponível.",
        "retryable": True,
        "details": {"module": "vector_store", "timeout_ms": 5000},
    }
    assert StructuredError.from_dict(json.loads(json.dumps(error.to_dict()))) == error


def test_structured_error_is_immutable() -> None:
    error = make_error()

    with pytest.raises(dataclasses.FrozenInstanceError):
        error.message = "outra"  # type: ignore[misc]
    with pytest.raises(TypeError):
        error.details["novo"] = 1  # type: ignore[index]


def test_details_are_copied_from_the_caller() -> None:
    source = {"a": 1}
    error = make_error(details=source)
    source["b"] = 2

    assert dict(error.details) == {"a": 1}


def test_details_default_to_empty() -> None:
    error = StructuredError(ErrorCode.INTERNAL_ERROR, "falha", False)

    assert dict(error.details) == {}


@pytest.mark.parametrize(
    "overrides",
    [
        {"message": "m" * 2048},
        {"details": {f"k{i}": i for i in range(20)}},
        {"details": {"k" * 64: 1}},
        {"details": {"k": "v" * 1024}},
        {"details": {"flag": True, "ratio": 0.5, "name": "x"}},
    ],
)
def test_values_at_the_limits_are_accepted(overrides: dict[str, object]) -> None:
    make_error(**overrides)


@pytest.mark.parametrize(
    "overrides",
    [
        {"message": "m" * 2049},
        {"message": ""},
        {"details": {f"k{i}": i for i in range(21)}},
        {"details": {"k" * 65: 1}},
        {"details": {"": 1}},
        {"details": {"k": "v" * 1025}},
        {"details": {"k": float("nan")}},
        {"details": {"k": {"aninhado": 1}}},
        {"details": {1: "chave não textual"}},
        {"details": "não é um mapa"},
        {"code": "UNAVAILABLE"},
        {"retryable": "sim"},
        {"message": 7},
    ],
)
def test_values_beyond_the_limits_are_rejected(overrides: dict[str, object]) -> None:
    with pytest.raises(InvalidInputError):
        make_error(**overrides)


def test_total_size_is_measured_in_utf8_bytes_not_characters() -> None:
    four_byte_text = "😀" * 1024  # 1.024 caracteres, 4.096 bytes
    details = {f"k{i}": four_byte_text for i in range(4)}

    with pytest.raises(InvalidInputError):
        make_error(details=details)


def test_total_size_above_16_kib_is_rejected_even_when_each_field_fits() -> None:
    details = {f"k{i:02d}": "v" * 1024 for i in range(20)}

    with pytest.raises(InvalidInputError):
        make_error(message="m" * 2048, details=details)


def test_size_just_under_16_kib_is_accepted() -> None:
    details = {f"k{i:02d}": "v" * 1024 for i in range(12)}

    make_error(message="m" * 2048, details=details)


def test_rejection_does_not_echo_the_refused_value_or_mask_the_error() -> None:
    secret = "segredo-" + "x" * 3000

    with pytest.raises(InvalidInputError) as caught:
        make_error(message=secret)

    assert caught.value.code is ErrorCode.INVALID_INPUT
    assert "segredo" not in caught.value.diagnostic
    assert len(caught.value.diagnostic) < 100


def test_unpaired_surrogates_are_rejected_instead_of_crashing() -> None:
    with pytest.raises(InvalidInputError):
        make_error(message="\ud800")


@pytest.mark.parametrize(
    "data",
    [
        {"code": "UNAVAILABLE", "message": "m", "retryable": True, "extra": 1},
        {"code": "UNAVAILABLE", "message": "m"},
        {"code": "INEXISTENTE", "message": "m", "retryable": True},
        "não é um mapa",
    ],
)
def test_from_dict_rejects_unknown_missing_and_invalid_fields(data: object) -> None:
    with pytest.raises(InvalidInputError):
        StructuredError.from_dict(data)  # type: ignore[arg-type]


def test_from_dict_accepts_missing_details() -> None:
    error = StructuredError.from_dict({"code": "CONFLICT", "message": "m", "retryable": False})

    assert error.code is ErrorCode.CONFLICT
    assert dict(error.details) == {}


def _serialized_size(message: str, details: Mapping[str, object]) -> int:
    payload = {"code": "UNAVAILABLE", "message": message, "retryable": True, "details": details}
    return len(json.dumps(payload, ensure_ascii=False).encode("utf-8"))


def test_total_size_boundary_is_exactly_16_kib() -> None:
    details = {f"k{i:02d}": "v" * 1024 for i in range(14)}
    padding = 16 * 1024 - _serialized_size("", details)
    assert 1 <= padding <= 2048

    make_error(message="m" * padding, details=details)
    with pytest.raises(InvalidInputError):
        make_error(message="m" * (padding + 1), details=details)


def test_huge_integers_are_rejected_instead_of_leaking_value_error() -> None:
    with pytest.raises(InvalidInputError):
        make_error(details={"k": 10**5000})


@pytest.mark.parametrize(
    "overrides",
    [
        {"message": "SEGREDO" * 400},
        {"details": {"SEGREDO" * 20: 1}},
        {"details": {"k": "SEGREDO" * 300}},
        {"details": {f"SEGREDO{i}": i for i in range(21)}},
        {"details": {"k": {"SEGREDO": 1}}},
        {"details": {f"k{i:02d}": "SEGREDO" * 140 for i in range(20)}, "message": "m" * 2048},
    ],
)
def test_every_rejection_uses_a_short_fixed_message_without_the_refused_value(
    overrides: dict[str, object],
) -> None:
    with pytest.raises(InvalidInputError) as caught:
        make_error(**overrides)

    assert "SEGREDO" not in caught.value.diagnostic
    assert len(caught.value.diagnostic) < 100


@pytest.mark.parametrize(("exception_type", "code"), TYPED_EXCEPTIONS)
def test_no_typed_exception_decides_retryability(
    exception_type: type[HarnessError], code: str
) -> None:
    assert not hasattr(exception_type("x"), "retryable")


def test_unencodable_text_in_details_is_not_blamed_on_the_message() -> None:
    with pytest.raises(InvalidInputError) as caught:
        make_error(details={"\ud800": 1})

    assert caught.value.diagnostic == "Campo inválido: error."

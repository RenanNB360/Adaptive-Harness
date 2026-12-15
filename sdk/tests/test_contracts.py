import json
from collections.abc import Mapping
from typing import Any

import pytest
from harness_sdk._validation import JsonValue
from harness_sdk.contracts.invocation import InvocationHandler
from harness_sdk.contracts.lifecycle import HealthReport, HealthStatus, ModuleLifecycle
from harness_sdk.contracts.policy import Policy, PolicyDecision, PolicyEffect
from harness_sdk.contracts.registry import PluginRegistry
from harness_sdk.errors import ErrorCode, InvalidInputError
from harness_sdk.models.descriptors import (
    CapabilityDescriptor,
    CapabilityKind,
    ModuleDescriptor,
    SideEffect,
)
from harness_sdk.models.envelope import InvocationRequest, InvocationResponse, InvocationStatus
from harness_sdk.models.identifiers import CapabilityId, ContractId, ModuleId, PermissionId
from harness_sdk.models.versions import Version

CAPABILITY = CapabilityDescriptor(
    id=CapabilityId("knowledge.retrieve"),
    module_id=ModuleId("retrieval_engine"),
    contract=ContractId("retrieval.v1"),
    description="Pesquisa documentos.",
    kind=CapabilityKind.TOOL,
    side_effect=SideEffect.READ_ONLY,
    permission=PermissionId("knowledge.read"),
)
REQUEST = InvocationRequest(
    run_id="r",
    invocation_id="i",
    capability_id=CapabilityId("knowledge.retrieve"),
    contract_version=ContractId("retrieval.v1"),
)


class FakeModule:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def initialize(self, config: Mapping[str, JsonValue]) -> None:
        self.calls.append(f"initialize:{sorted(config)}")

    def health(self) -> HealthReport:
        return HealthReport(HealthStatus.HEALTHY)

    def shutdown(self) -> None:
        self.calls.append("shutdown")

    def describe_capabilities(self) -> tuple[CapabilityDescriptor, ...]:
        return (CAPABILITY,)


class FakeHandler:
    def invoke(self, request: InvocationRequest) -> InvocationResponse:
        return InvocationResponse(
            status=InvocationStatus.OK, duration_ms=1, output={"echo": request.run_id}
        )


class FakeRegistry:
    def __init__(self) -> None:
        self.modules: list[ModuleDescriptor] = []
        self.capabilities: list[tuple[CapabilityDescriptor, InvocationHandler]] = []

    def register_module(self, descriptor: ModuleDescriptor) -> None:
        self.modules.append(descriptor)

    def register_capability(
        self, descriptor: CapabilityDescriptor, handler: InvocationHandler
    ) -> None:
        self.capabilities.append((descriptor, handler))


class DenyAll:
    def authorize(
        self, capability: CapabilityDescriptor, request: InvocationRequest
    ) -> PolicyDecision:
        return PolicyDecision(PolicyEffect.DENY, ErrorCode.PERMISSION_DENIED, "negado por padrão")


def test_module_lifecycle_contract_is_usable_through_the_protocol() -> None:
    module: ModuleLifecycle = FakeModule()

    module.initialize({"a": 1})
    assert module.health().status is HealthStatus.HEALTHY
    assert module.describe_capabilities() == (CAPABILITY,)
    module.shutdown()
    assert isinstance(module, ModuleLifecycle)


def test_invocation_handler_contract_is_usable_through_the_protocol() -> None:
    handler: InvocationHandler = FakeHandler()

    response = handler.invoke(REQUEST)

    assert response.status is InvocationStatus.OK
    assert dict(response.output or {}) == {"echo": "r"}
    assert isinstance(handler, InvocationHandler)


def test_plugin_registry_contract_receives_descriptors_and_handlers() -> None:
    fake = FakeRegistry()
    registry: PluginRegistry = fake
    handler = FakeHandler()
    module = ModuleDescriptor(
        id=ModuleId("retrieval_engine"),
        version=Version(0, 1, 0),
        display_name="Retrieval Engine",
        description="Recupera trechos.",
        category="knowledge",
        provides=(CAPABILITY,),
    )

    registry.register_module(module)
    registry.register_capability(CAPABILITY, handler)

    assert fake.modules == [module]
    assert fake.capabilities == [(CAPABILITY, handler)]
    assert isinstance(registry, PluginRegistry)


def test_policy_contract_returns_structured_decisions() -> None:
    policy: Policy = DenyAll()

    decision = policy.authorize(CAPABILITY, REQUEST)

    assert decision.effect is PolicyEffect.DENY
    assert decision.code is ErrorCode.PERMISSION_DENIED
    assert isinstance(policy, Policy)


@pytest.mark.parametrize("protocol", [ModuleLifecycle, InvocationHandler, PluginRegistry, Policy])
def test_incomplete_implementations_do_not_satisfy_the_protocols(protocol: Any) -> None:
    class Incomplete:
        pass

    assert not isinstance(Incomplete(), protocol)


def test_health_report_round_trips_and_validates() -> None:
    report = HealthReport(HealthStatus.DEGRADED, "índice em reconstrução")

    assert report.to_dict() == {"status": "degraded", "detail": "índice em reconstrução"}
    assert HealthReport.from_dict(json.loads(json.dumps(report.to_dict()))) == report
    assert HealthReport(HealthStatus.UNAVAILABLE).detail == ""
    assert [status.value for status in HealthStatus] == ["healthy", "degraded", "unavailable"]


@pytest.mark.parametrize(
    "args",
    [("healthy", ""), (HealthStatus.HEALTHY, 5), (HealthStatus.HEALTHY, "x" * 257)],
)
def test_invalid_health_report_is_rejected(args: tuple[Any, Any]) -> None:
    with pytest.raises(InvalidInputError):
        HealthReport(*args)


def test_health_report_accepts_the_maximum_detail_and_rejects_bad_data() -> None:
    HealthReport(HealthStatus.HEALTHY, "x" * 256)
    with pytest.raises(InvalidInputError):
        HealthReport.from_dict({"status": "healthy", "extra": 1})
    with pytest.raises(InvalidInputError):
        HealthReport.from_dict({"status": "talvez"})


def test_policy_decision_allow_and_deny_round_trip() -> None:
    allow = PolicyDecision(PolicyEffect.ALLOW)
    deny = PolicyDecision(PolicyEffect.DENY, ErrorCode.PERMISSION_DENIED, "sem permissão")

    assert allow.to_dict() == {"effect": "allow", "code": None, "reason": ""}
    assert deny.to_dict() == {
        "effect": "deny",
        "code": "PERMISSION_DENIED",
        "reason": "sem permissão",
    }
    assert PolicyDecision.from_dict(json.loads(json.dumps(allow.to_dict()))) == allow
    assert PolicyDecision.from_dict(json.loads(json.dumps(deny.to_dict()))) == deny


@pytest.mark.parametrize(
    "args",
    [
        (PolicyEffect.ALLOW, ErrorCode.PERMISSION_DENIED, ""),
        (PolicyEffect.DENY, None, "sem código"),
        ("allow", None, ""),
        (PolicyEffect.DENY, "PERMISSION_DENIED", ""),
        (PolicyEffect.DENY, ErrorCode.PERMISSION_DENIED, "x" * 257),
        (PolicyEffect.DENY, ErrorCode.PERMISSION_DENIED, 5),
    ],
)
def test_invalid_policy_decision_is_rejected(args: tuple[Any, Any, Any]) -> None:
    with pytest.raises(InvalidInputError):
        PolicyDecision(*args)


@pytest.mark.parametrize(
    "data",
    [
        {"effect": "allow", "extra": 1},
        {"effect": "talvez"},
        {"effect": "deny", "code": "INEXISTENTE"},
        {"code": "CONFLICT"},
    ],
)
def test_policy_decision_from_dict_rejects_bad_data(data: Any) -> None:
    with pytest.raises(InvalidInputError):
        PolicyDecision.from_dict(data)

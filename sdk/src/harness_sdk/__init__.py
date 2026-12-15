"""Contratos públicos compartilhados da plataforma (SDK). Sem dependências externas."""

from harness_sdk._validation import JsonValue
from harness_sdk.contracts.invocation import InvocationHandler
from harness_sdk.contracts.lifecycle import HealthReport, HealthStatus, ModuleLifecycle
from harness_sdk.contracts.policy import Policy, PolicyDecision, PolicyEffect
from harness_sdk.contracts.registry import PluginRegistry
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
from harness_sdk.models.descriptors import (
    CapabilityDescriptor,
    CapabilityKind,
    DependencyRequirement,
    ModuleDescriptor,
    SideEffect,
)
from harness_sdk.models.envelope import InvocationRequest, InvocationResponse, InvocationStatus
from harness_sdk.models.identifiers import CapabilityId, ContractId, ModuleId, PermissionId
from harness_sdk.models.versions import Version, VersionConstraint

__all__ = [
    "BudgetExceededError",
    "CapabilityDescriptor",
    "CapabilityId",
    "CapabilityKind",
    "CapabilityNotFoundError",
    "ConflictError",
    "ContractId",
    "DeadlineExceededError",
    "DependencyRequirement",
    "ErrorCode",
    "HarnessError",
    "HealthReport",
    "HealthStatus",
    "InternalError",
    "InvalidInputError",
    "InvocationHandler",
    "InvocationRequest",
    "InvocationResponse",
    "InvocationStatus",
    "JsonValue",
    "ModuleDescriptor",
    "ModuleId",
    "ModuleLifecycle",
    "PermissionDeniedError",
    "PermissionId",
    "PluginRegistry",
    "Policy",
    "PolicyDecision",
    "PolicyEffect",
    "SideEffect",
    "StructuredError",
    "UnavailableError",
    "Version",
    "VersionConstraint",
    "VersionMismatchError",
]

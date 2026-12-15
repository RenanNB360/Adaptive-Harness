import harness_sdk

EXPECTED_PUBLIC_NAMES = {
    # erros
    "ErrorCode",
    "HarnessError",
    "InvalidInputError",
    "CapabilityNotFoundError",
    "UnavailableError",
    "PermissionDeniedError",
    "VersionMismatchError",
    "DeadlineExceededError",
    "BudgetExceededError",
    "ConflictError",
    "InternalError",
    "StructuredError",
    # modelos
    "ModuleId",
    "CapabilityId",
    "ContractId",
    "PermissionId",
    "Version",
    "VersionConstraint",
    "CapabilityKind",
    "SideEffect",
    "DependencyRequirement",
    "CapabilityDescriptor",
    "ModuleDescriptor",
    "InvocationStatus",
    "InvocationRequest",
    "InvocationResponse",
    "JsonValue",
    # contratos
    "HealthStatus",
    "HealthReport",
    "ModuleLifecycle",
    "PluginRegistry",
    "InvocationHandler",
    "PolicyEffect",
    "PolicyDecision",
    "Policy",
}


def test_package_exposes_exactly_the_documented_public_api() -> None:
    assert set(harness_sdk.__all__) == EXPECTED_PUBLIC_NAMES
    assert len(harness_sdk.__all__) == len(set(harness_sdk.__all__))


def test_every_public_name_resolves() -> None:
    for name in harness_sdk.__all__:
        assert hasattr(harness_sdk, name), name


def test_public_api_is_usable_from_the_top_level_package() -> None:
    module = harness_sdk.ModuleDescriptor(
        id=harness_sdk.ModuleId("document_ingestion"),
        version=harness_sdk.Version.parse("0.1.0"),
        display_name="Document Ingestion",
        description="Ingere documentos.",
        category="knowledge",
    )

    assert harness_sdk.ModuleDescriptor.from_dict(module.to_dict()) == module

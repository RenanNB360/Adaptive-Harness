"""Contrato de registro usado pelo ponto de entrada de um plugin."""

from typing import Protocol, runtime_checkable

from harness_sdk.contracts.invocation import InvocationHandler
from harness_sdk.models.descriptors import CapabilityDescriptor, ModuleDescriptor


@runtime_checkable
class PluginRegistry(Protocol):
    def register_module(self, descriptor: ModuleDescriptor) -> None: ...

    def register_capability(
        self, descriptor: CapabilityDescriptor, handler: InvocationHandler
    ) -> None: ...

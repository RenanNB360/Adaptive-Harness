"""Contrato do tratador de invocação, implementado pelos módulos e chamado pelo Gateway."""

from typing import Protocol, runtime_checkable

from harness_sdk.models.envelope import InvocationRequest, InvocationResponse


@runtime_checkable
class InvocationHandler(Protocol):
    def invoke(self, request: InvocationRequest) -> InvocationResponse: ...

"""Fixtures globais: todo teste roda isolado, sem rede e sem serviços externos."""

import socket
from collections.abc import Iterator
from typing import Any

import pytest

NETWORK_MARKERS = {"integration", "external"}


@pytest.fixture(autouse=True)
def block_network(
    request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch
) -> Iterator[None]:
    """Falha qualquer tentativa de conexão de rede, salvo em testes marcados explicitamente."""
    if NETWORK_MARKERS & {marker.name for marker in request.node.iter_markers()}:
        yield
        return

    def refuse(*_args: Any, **_kwargs: Any) -> None:
        raise RuntimeError("Acesso à rede bloqueado: use dublês nos testes (ADR 0003).")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket.socket, "connect_ex", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    yield

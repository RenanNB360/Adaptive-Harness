import socket

import pytest


def test_network_is_blocked_by_default() -> None:
    with pytest.raises(RuntimeError, match="Acesso à rede bloqueado"), socket.socket() as sock:
        sock.connect(("127.0.0.1", 9))


def test_create_connection_is_blocked_by_default() -> None:
    with pytest.raises(RuntimeError, match="Acesso à rede bloqueado"):
        socket.create_connection(("127.0.0.1", 9))

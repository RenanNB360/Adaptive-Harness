"""Identificadores tipados e validados de módulos, capacidades, contratos e permissões."""

import re
from dataclasses import dataclass
from typing import ClassVar

from harness_sdk.errors import reject


@dataclass(frozen=True)
class _Identifier:
    value: str
    _kind: ClassVar[str] = "identificador"
    _pattern: ClassVar[re.Pattern[str]]
    _max_length: ClassVar[int] = 128

    def __post_init__(self) -> None:
        if (
            not isinstance(self.value, str)
            or len(self.value) > self._max_length
            or self._pattern.fullmatch(self.value) is None
        ):
            raise reject(self._kind)

    def __str__(self) -> str:
        return self.value


class ModuleId(_Identifier):
    """Identificador de módulo, por exemplo `document_ingestion`."""

    _kind = "module_id"
    _pattern = re.compile(r"[a-z][a-z0-9_]{1,63}")


class CapabilityId(_Identifier):
    """Identificador de capacidade, por exemplo `knowledge.retrieve`."""

    _kind = "capability_id"
    _pattern = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+")


class PermissionId(_Identifier):
    """Identificador de permissão, por exemplo `knowledge.read`."""

    _kind = "permission_id"
    _pattern = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+")


class ContractId(_Identifier):
    """Identificador de contrato versionado, por exemplo `retrieval.v1`."""

    _kind = "contract_id"
    _pattern = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*\.v[1-9][0-9]*")

    @property
    def name(self) -> str:
        return self.value.rsplit(".v", maxsplit=1)[0]

    @property
    def major(self) -> int:
        return int(self.value.rsplit(".v", maxsplit=1)[1])

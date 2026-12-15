"""Auxiliares internos de validação e de JSON imutável usados pelos DTOs do SDK."""

import math
import re
from collections.abc import Mapping, Sequence
from types import MappingProxyType

from harness_sdk.errors import reject

type JsonValue = str | int | float | bool | None | Sequence[JsonValue] | Mapping[str, JsonValue]

MAX_JSON_DEPTH = 32
SNAKE_NAME = re.compile(r"[a-z][a-z0-9_]*")


def mapping_with_keys(
    data: object, required: frozenset[str], optional: frozenset[str] = frozenset()
) -> Mapping[str, object]:
    """Exige um mapa sem campos desconhecidos e com todos os campos obrigatórios."""
    if not isinstance(data, Mapping) or not required <= data.keys() <= required | optional:
        raise reject("dados")
    return data


def instance_of[T](value: object, expected: type[T], field_name: str) -> T:
    if not isinstance(value, expected) or isinstance(value, bool) and expected is not bool:
        raise reject(field_name)
    return value


def text(value: object, field_name: str) -> str:
    """Texto não vazio e sem espaços nas pontas."""
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise reject(field_name)
    return value


def flag(value: object, field_name: str) -> bool:
    if not isinstance(value, bool):
        raise reject(field_name)
    return value


def positive_int(value: object, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise reject(field_name)
    return value


def snake_name(value: object, field_name: str) -> str:
    name = text(value, field_name)
    if len(name) > 64 or SNAKE_NAME.fullmatch(name) is None:
        raise reject(field_name)
    return name


def enum_member[T](enum_type: type[T], value: object, field_name: str) -> T:
    """Aceita o membro ou o seu valor textual (usado na reconstrução a partir de JSON)."""
    if isinstance(value, enum_type):
        return value
    try:
        return enum_type(value)  # type: ignore[call-arg]
    except ValueError:
        raise reject(field_name) from None


def freeze_json(value: object, field_name: str, depth: int = 0) -> JsonValue:
    """Copia um valor JSON para uma forma imutável: mapas somente leitura e tuplas."""
    if depth > MAX_JSON_DEPTH:
        raise reject(field_name)
    if value is None or isinstance(value, str | bool | int):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise reject(field_name)
        return value
    if isinstance(value, Mapping):
        if not all(isinstance(key, str) for key in value):
            raise reject(field_name)
        return MappingProxyType(
            {key: freeze_json(item, field_name, depth + 1) for key, item in value.items()}
        )
    if isinstance(value, list | tuple):
        return tuple(freeze_json(item, field_name, depth + 1) for item in value)
    raise reject(field_name)


def thaw_json(value: JsonValue) -> object:
    """Converte a forma imutável de volta para dict, list e valores simples."""
    if isinstance(value, Mapping):
        return {key: thaw_json(item) for key, item in value.items()}
    if isinstance(value, list | tuple):
        return [thaw_json(item) for item in value]
    return value


def frozen_mapping(value: object, field_name: str) -> MappingProxyType[str, JsonValue]:
    """Valida um mapa JSON e o devolve como cópia imutável."""
    if not isinstance(value, Mapping):
        raise reject(field_name)
    frozen = freeze_json(value, field_name)
    if not isinstance(frozen, MappingProxyType):
        raise reject(field_name)
    return frozen

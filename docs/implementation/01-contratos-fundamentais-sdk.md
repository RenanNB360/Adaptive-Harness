# Etapa 01 — Contratos fundamentais do SDK

## Objetivo

Entregar no `harness-sdk` os contratos públicos mínimos: identificadores, versões, descritores,
interfaces `Protocol`, envelope de invocação e erros estruturados. Plano:
[etapa-01-contratos-fundamentais-sdk.md](../../agent-docs/etapa-01-contratos-fundamentais-sdk.md).
Decisões: [ADR 0004](../adr/0004-contratos-fundamentais-do-sdk.md) e
[ADR 0005](../adr/0005-tratamento-de-erros-no-gateway.md) (a parte do Gateway é da Etapa 10).

## Arquivos criados

`sdk/src/harness_sdk/`:

- `errors.py`: `ErrorCode` (nove valores estáveis), `HarnessError` e nove exceções tipadas,
  `StructuredError` com os limites de 2.048 / 20 / 64 / 1.024 / 16 KiB.
- `_validation.py`: auxiliares internos de validação e de JSON imutável (`JsonValue`).
- `models/identifiers.py`: `ModuleId`, `CapabilityId`, `PermissionId`, `ContractId`.
- `models/versions.py`: `Version`, `VersionConstraint` (e `VersionClause`, `ComparisonOperator`).
- `models/descriptors.py`: `DependencyRequirement`, `CapabilityDescriptor`, `ModuleDescriptor`,
  `CapabilityKind`, `SideEffect`.
- `models/envelope.py`: `InvocationRequest`, `InvocationResponse`, `InvocationStatus`.
- `contracts/`: `ModuleLifecycle` (+ `HealthReport`, `HealthStatus`), `PluginRegistry`,
  `InvocationHandler`, `Policy` (+ `PolicyDecision`, `PolicyEffect`).
- `__init__.py` com a API pública explícita (`__all__`, 35 nomes).

Testes: `sdk/tests/test_errors.py`, `test_identifiers.py`, `test_versions.py`,
`test_descriptors.py`, `test_envelope.py`, `test_contracts.py`, `test_public_api.py` e
`tests/architecture/test_sdk_contract_boundaries.py`.

## Decisões de implementação

As decisões do ADR 0004 foram seguidas. Onde o ADR não fixava um valor, escolhi o seguinte, que
fica registrado aqui para revisão:

- `HealthReport.detail` e `PolicyDecision.reason`: até 256 caracteres.
- Campos de texto de descritores e envelope (descrições, `run_id` e semelhantes): não vazios e sem
  espaços nas pontas. Sem limite máximo nesta etapa; os limites de tamanho são do Gateway (Etapa 10).
- Restrição de versão: até 64 caracteres; texto de versão até 32; cada componente até 2³¹−1 (evita `ValueError` com inteiros gigantes). JSON dos esquemas: profundidade máxima de 32.
- Regras além do plano, para revisão: `requires` não aceita a mesma capacidade duas vezes; `category` e as chaves de `scope` seguem `[a-z][a-z0-9_]*`; `PolicyDecision` exige `code` no `deny` e o proíbe no `allow`; os `Protocol`s são `runtime_checkable`.
- `deadline`: data e hora com fuso, em ISO 8601 no JSON.
- Valores com mapas imutáveis (`MappingProxyType`) não são hasheáveis. Os identificadores e as
  versões são.
- Rejeições usam `InvalidInputError` com mensagem fixa (`Campo inválido: <campo>.`), sem repetir o
  valor recusado.

## Validação (15/12/2026, Python 3.12.16, `uv sync --locked`)

- `uv run ruff check .`, `ruff format --check .`, `uv run mypy` (modo estrito) e `uv run actionlint`: sem erros.
- `uv run pytest --cov` e o executável `pytest` puro: **326 testes aprovados**. Cobertura de 99,18%
  (mínimo de 90%). O teste de wheel confirma que os subpacotes novos entram no empacotamento.
- Mutação: um arquivo no Core com `import openai` e uma classe `ModuleDescriptor` faz três testes de
  arquitetura falharem.
- Seams testados: construtores e validação dos valores públicos, ida e volta em JSON, `Protocol`s
  com dublês, contrato de erros e testes de arquitetura (o mesmo conjunto da seção 4 do plano).

## Revisão de código

A revisão (padrões e spec) apontou, e foi corrigido antes do commit: `ValueError` vazando com inteiros
gigantes (em `StructuredError` e nas versões); `assert isinstance` usado como validação (trocado por
`frozen_mapping`); `reject` duplicado (agora só em `errors.py`); `ContractId` que aceitava hífen no fim (`a-.v1`); nomes de campo genéricos no envelope;
testes sem a fronteira exata de 16 KiB, com a rejeição só de `message` e um teste tautológico (removido).

Ficou como julgamento, sem correção: repetição de roteiro entre os `from_dict` e uso de `cast` e
`# type: ignore[arg-type]` neles; `descriptors.py` e `errors.py` com mais de uma responsabilidade;
`ContractId.name` e `.major` sem uso ainda; `HarnessError.code` reatribuível na instância; mensagens
`from_dict` genéricas ("dados"); ida e volta textual de `VersionConstraint` normaliza (`>=1` vira `>=1.0.0`).

## Limitações

- Os descritores não verificam "sem segredos, entrypoints ou caminhos" (texto livre passa); isso é
  responsabilidade do carregador de manifestos (Etapa 03).

- O SDK define os contratos, mas ninguém os implementa ainda: Core, Gateway e módulos vêm nas
  etapas seguintes. `InvocationHandler.invoke` e `Policy.authorize` ainda não recebem o contexto de
  execução (Etapa 02).
- O truncamento e a sanitização de erros não existem no SDK por decisão (ADR 0005, Etapa 10).
- Os `Protocol`s são verificados em tempo de execução só pela presença dos métodos, não pelas
  assinaturas. A conferência das assinaturas é feita pelo mypy.
- Não há validação de uma entrada contra o `input_schema` (Etapa 10) nem carregador de manifestos
  TOML (Etapa 03).

## Próximo passo

Etapa 02: contexto de execução e telemetria básica.

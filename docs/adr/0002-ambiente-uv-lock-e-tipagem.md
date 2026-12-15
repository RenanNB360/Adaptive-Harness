# ADR 0002 — Ambiente com uv, lock, tipagem e convenções de teste

**Status:** aceito em 15/12/2026. Complementa o [ADR 0001](0001-empacotamento-python.md).

## Contexto

A auditoria da Etapa 00 ([auditoria-etapa-00.md](../implementation/auditoria-etapa-00.md))
apontou ambiente sem lock, política de tipagem sem verificador, `pytest` puro quebrando,
Core sem dependência declarada no SDK e ausência de decisão sobre dependências.

## Decisões

- **Ambiente e dependências:** uv, em vez de `venv` + pip. A raiz é um workspace uv com os
  membros `sdk` e `core`. O ambiente fica em `.venv/` (criado e mantido pelo uv). O
  `uv.lock` é versionado e o CI instala com `uv sync --locked`.
- **Python:** 3.12 exatamente (`requires-python = ">=3.12,<3.13"` na raiz e `.python-version`).
  Os pacotes publicáveis mantêm `>=3.12`. Não haverá outras versões (ADR 0003).
- **Dependências de desenvolvimento:** grupo `dev` (PEP 735) na raiz, com versões exatas (ADR 0003).
- **Tipagem:** mypy em modo estrito, configurado em `[tool.mypy]` na raiz, aplicado a
  `sdk/`, `core/`, `tests/` e `ci/`. Os pacotes publicam `py.typed`. Escolhido por maturidade
  e por exigir uma única ferramenta no CI.
- **Core depende do SDK:** `harness-sdk` é dependência declarada do `harness-core`; o inverso
  é proibido. O teste de arquitetura confere imports e metadados, aceita só biblioteca padrão
  e a lista de permissões por pacote, bloqueia importações dinâmicas e falha se não analisar
  arquivos.
- **pytest:** `pythonpath = ["."]` permite importar `ci.retrieval_metrics` também com o
  executável `pytest` puro. Os marcadores `integration`, `e2e`, `external` e `performance`
  estão registrados.
- **Documento mestre:** `HARNESS_PLATFORM_CONSOLIDATED.md` fica em `agent-docs/`, e não na
  raiz como na seção 1.2 do roteiro, para acompanhar o clone nas duas máquinas.
- **Backend de build:** setuptools (`>=77`), mantido do ADR 0001.

## Consequências

Qualquer máquina reproduz o ambiente com `uv sync --locked`. Atualizar dependências passa a
ser uma mudança explícita no `uv.lock`. Quem não tem uv precisa instalá-lo primeiro.

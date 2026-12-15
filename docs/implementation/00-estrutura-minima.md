# Etapa 00 — Estrutura mínima do monorepo

## Objetivo

Preparar o repositório e o ambiente Python: pacotes instaláveis `harness-sdk` e
`harness-core`, qualidade centralizada e primeira suíte verde, sem serviços externos.

## Arquivos criados

- Raiz: `pyproject.toml` (workspace uv, pytest, mypy), `uv.lock`, `.python-version`,
  `ruff.toml`, `README.md`, `.gitignore`, `LICENSE`.
- `sdk/` e `core/`: `pyproject.toml`, `src/<pacote>/__init__.py`, `py.typed` e
  `tests/test_import_*.py`.
- `tests/architecture/test_dependency_direction.py`.
- `docs/adr/0001`, `0002` e `0003` (escopo, versões fixas, cobertura e CI), mais `CONTRIBUTING.md`.
- `conftest.py` (bloqueio de rede), `tests/test_network_guard.py` e `tests/packaging/test_wheels.py`.
- `agent-docs/` (documentos de referência e diário), versionada de propósito.
- Fora do escopo estrito da etapa, vindos com a CI: `.github/workflows/ci.yml`, `ci/`,
  `tests/evaluation/` e `tests/fixtures/`.

## Decisões

Registradas nos ADRs [0001](../adr/0001-empacotamento-python.md) e
[0002](../adr/0002-ambiente-uv-lock-e-tipagem.md) e [0003](../adr/0003-escopo-politicas-e-qualidade.md): Python 3.12 único, setuptools com layout
`src`, uv com lock versionado e manual, ferramentas com versões exatas, mypy estrito, Core dependendo do SDK,
cobertura mínima de 90% com testes dublados, teste de wheel e actionlint.

## Validação (15/12/2026, Python 3.12.16, `uv sync --locked`)

- `uv run ruff check .` e `uv run ruff format --check .`: aprovados.
- `uv run mypy` e `uv run actionlint`: sem erros.
- `uv run pytest --cov` e `pytest` puro: 27 testes aprovados, cobertura de 95,35% (mínimo de 90%).
  Dois de importação, 13 de arquitetura (incluindo 9 casos do próprio verificador), 6 de wheel e
  2 do bloqueio de rede, mais 4 de avaliação de retrieval, que pertencem à CI e não à Etapa 00.
- Auditoria completa: [auditoria-etapa-00.md](auditoria-etapa-00.md).

## Limitações

A cobertura dos pacotes é vazia porque ainda não têm código; o percentual vem de `ci/`. Os extras da CI vieram antes dos contratos do SDK.

## Próximo passo

Etapa 01: contratos fundamentais do SDK.

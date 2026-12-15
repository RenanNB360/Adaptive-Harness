# ADR 0003 — Escopo do repositório, versões fixas, qualidade e CI

**Status:** aceito em 15/12/2026. Complementa os ADRs [0001](0001-empacotamento-python.md) e [0002](0002-ambiente-uv-lock-e-tipagem.md).

## Contexto

O repositório é um projeto pessoal de estudo e referência, público para consulta, e não uma
biblioteca mantida para uma comunidade. Isso define quanto esforço de manutenção faz sentido.

## Decisões

- **Escopo:** projeto pessoal e não comercial, licenciado sob PolyForm Noncommercial 1.0.0.
  **Nenhuma contribuição externa é aceita** (ver `CONTRIBUTING.md`). Quem quiser usar o código
  clona o repositório e assume a atualização por conta própria.
- **Python:** somente 3.12 (`>=3.12,<3.13` na raiz, `.python-version` e CI). Não haverá matriz
  de versões nem suporte a múltiplas versões do Python.
- **Dependências fixadas:** as ferramentas de desenvolvimento usam versões exatas no grupo `dev`
  da raiz: actionlint-py 1.7.12.25, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.7,
  setuptools 84.2.1. Elas permanecem documentadas e fixadas junto do repositório; o `uv.lock`
  guarda também as dependências transitivas.
- **Lock manual:** o `uv.lock` é versionado e **só é atualizado manualmente** (`uv lock --upgrade`),
  quando o dono decidir. Não há bot de atualização. O CI instala com `uv sync --locked`.
- **Estrutura oficial:** `.github/` e `ci/` passam a constar na árvore do documento mestre,
  junto de `agent-docs/`, `uv.lock`, `.python-version`, `LICENSE` e `CONTRIBUTING.md`.
- **Testes sempre dublados:** nenhum teste acessa rede, API ou serviço externo. `conftest.py`
  bloqueia sockets em todo teste que não esteja marcado `integration` ou `external`, e o bloqueio
  tem teste próprio. Dublês determinísticos substituem modelos, bancos e serviços.
- **Cobertura mínima de 90%:** `fail_under = 90` em `[tool.coverage.report]`, medida sobre
  `harness_sdk`, `harness_core` e `ci`. O CI roda `pytest --cov`.
- **Teste de wheel:** `tests/packaging/test_wheels.py` constrói os wheels do SDK e do Core sem
  isolamento de build (usa o setuptools fixado, sem rede), compara o conteúdo com `src/`,
  confere metadados e dependência do Core no SDK, e instala os wheels em um ambiente limpo para
  importá-los fora do repositório. Um arquivo de dados esquecido no empacotamento faz o teste falhar.
- **actionlint:** versão fixada (`actionlint-py`) no grupo `dev`, executada pelo CI e localmente
  com `uv run actionlint`.
- **Licença:** PolyForm Noncommercial 1.0.0. O texto do documento mestre foi corrigido.
- **Documentação de CI:** `agent_harness_ci_github_actions.md` foi atualizado de pip para uv.

## Consequências

O ambiente é reproduzível e estável, e não envelhece sozinho: pode ficar defasado em relação às
versões novas, o que é aceito. Rodar o projeto em outra versão do Python não é suportado. O teste
de wheel exige uv no ambiente e adiciona alguns décimos de segundo à suíte.

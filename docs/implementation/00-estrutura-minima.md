# Etapa 00 — Estrutura mínima do monorepo

A primeira entrega prepara os pacotes instaláveis `harness-sdk` e
`harness-core`, com layout `src` e inicializadores vazios. A raiz centraliza
o Ruff, o pytest e as dependências de desenvolvimento. A decisão de
empacotamento está no [ADR 0001](../adr/0001-empacotamento-python.md).

## Validação local

- Python 3.12.16 em ambiente virtual limpo.
- Instalação editável do SDK e do Core a partir da raiz.
- `ruff check .` e `ruff format --check .` aprovados.
- `python -m pytest` com quatro casos aprovados, dois de importação e dois de
  direção de dependências.

Os próximos incrementos são o CI mínimo e os contratos do SDK. O lock de
dependências e o verificador de tipos ainda estão pendentes.

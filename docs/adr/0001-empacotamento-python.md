# ADR 0001 — Empacotamento e versão de referência do Python

## Decisão

Usar Python 3.12 como versão mínima e manter SDK e Core como distribuições
setuptools independentes com layout `src`. O projeto raiz centraliza Ruff,
pytest e as dependências de desenvolvimento. Os pacotes são instalados em modo
editável durante o desenvolvimento.

## Consequências

Os testes de importação exercitam os pacotes instalados. A direção das
dependências permite que o Core use o SDK à medida que os contratos forem
introduzidos. As anotações de tipos começam nos contratos públicos, com a
escolha do verificador na etapa dos contratos.

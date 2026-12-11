# Diário de bordo — Adaptive Harness

## Primeira entrada — 11/12/2026 às 16:43 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex
- **Modelo:** GPT-6
- **Estado:** estrutura mínima e CI publicados na `main`. Os gates de ingestão e de retrieval estão preparados no workflow e começam desativados.

### 1. Estrutura mínima do projeto

| Caminho | O que foi entregue na Etapa 00 |
|---|---|
| `README.md` | Objetivo do projeto e comandos para preparar o ambiente, instalar os pacotes e rodar as verificações. |
| `pyproject.toml` e `ruff.toml` | Python 3.12 como versão de referência, dependências de desenvolvimento, descoberta dos testes e configuração central do Ruff. |
| `sdk/` | Pacote instalável com `pyproject.toml`, `src/harness_sdk/__init__.py` e `tests/test_import_sdk.py`. |
| `core/` | Pacote instalável com `pyproject.toml`, `src/harness_core/__init__.py` e `tests/test_import_core.py`. O Core poderá depender dos contratos públicos do SDK. |
| `tests/architecture/test_dependency_direction.py` | Verifica a direção das dependências, incluindo a independência do SDK em relação ao Core e do Core em relação às implementações concretas das features. |
| `docs/adr/` e `docs/implementation/` | Registro das decisões iniciais de empacotamento e Python, além das evidências da Etapa 00. |
| `.gitignore` | Exclui arquivos locais gerados pelo ambiente. `agent-docs/` é versionada para acompanhar o clone nas duas máquinas. |

As pastas dos próximos módulos entram conforme o roteiro avança. A estrutura mínima, a licença PolyForm Noncommercial 1.0.0 e a pasta `agent-docs/` foram publicadas na `main` no commit [`a44e5b5`](https://github.com/RenanNB360/Adaptive-Harness/commit/a44e5b5).

### 2. CI obrigatório desde a primeira entrega

- O workflow `.github/workflows/ci.yml` foi publicado na `main` no commit [`6411533`](https://github.com/RenanNB360/Adaptive-Harness/commit/6411533). Ele roda um job em push, pull request e disparo manual. A [primeira execução](https://github.com/RenanNB360/Adaptive-Harness/actions/runs/48863446847) passou.
- O job usa Python 3.12, instala `sdk/` e `core/` em modo editável e roda Ruff, compilação, pytest com cobertura e Gitleaks. Os resultados ficam nos logs do GitHub Actions.
- `ci/features.json` mantém `agent_eval`, `ingestion`, `rag`, `docker` e `integration` em `false`. Cada etapa opcional é ativada com a funcionalidade e seus testes. A integração exige Docker.
- Com o repositório público, `Validate Adaptive Harness` passou a ser obrigatório para integrar um pull request na `main`. A proteção vale para administradores e exige que a branch do PR esteja atualizada.

### 3. Gate de ingestão quando houver persistência

- A etapa de CI já está configurada para executar `tests/ingestion/` quando `ingestion` passar para `true`. A ativação depende da implementação da persistência e dos testes. O sinalizador é independente de `rag`.
- Ao implementar a persistência, validar o tipo, o tamanho e a legibilidade do arquivo, além dos metadados obrigatórios, antes de persistir o arquivo ou seus derivados.
- Retornar um motivo claro para a rejeição e testar que arquivos inválidos deixam zero registros persistidos.
- Testar que um arquivo válido é armazenado com os metadados esperados e que uma falha durante a persistência não deixa uma ingestão parcial visível.

### 4. Golden dataset como gate quando houver retrieval

- O dataset `tests/fixtures/rag_golden.jsonl` contém **8 perguntas** e o corpus em `tests/fixtures/rag_documents.jsonl` contém os documentos sintéticos. Cada linha contém `id`, `query` e `relevant_document_ids`.
- Cobrir 5 perguntas diretas, 2 paráfrases e 1 caso com termos parecidos em documentos diferentes.
- O avaliador em `ci/retrieval_metrics.py` calcula **Recall@3**, **MRR@3**, **Precision@3** e **nDCG@3**. A suíte padrão valida as fixtures e as métricas. Quando o retriever existir, o teste em `tests/rag/` deve indexar o corpus, usar a busca real com dados determinísticos e registrar as métricas no log do CI.
- Exigir que **cada uma das oito perguntas** recupere pelo menos um documento esperado entre os três primeiros resultados. Se alguma falhar, o CI falha e indica o ID da pergunta.

### Sequência de implementação

1. Criar e validar a estrutura mínima da Etapa 00.
2. Publicar o CI após a estrutura mínima e torná-lo obrigatório para merge na `main`.
3. Ativar o gate de ingestão junto com a persistência e seus testes.
4. Conectar o golden dataset ao retriever real e ativar o gate no CI.

### Referências locais

- [Arquitetura e roteiro consolidados](HARNESS_PLATFORM_CONSOLIDATED.md)
- [CI incremental com GitHub Actions](agent_harness_ci_github_actions.md)


## Segunda entrada — 11/12/2026 às 16:50 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Escopo:** estrutura mínima da Etapa 00, com empacotamento, testes de importação e de dependências, configurações de desenvolvimento e licença PolyForm Noncommercial 1.0.0.
- **Validação:** Ruff e quatro testes passaram em Python 3.12.16. Consulte o [registro da Etapa 00](../docs/implementation/00-estrutura-minima.md).
- **Decisão de versionamento:** incluir `agent-docs/` no repositório para que os documentos acompanhem os clones nas duas máquinas. Esta decisão substitui a exclusão planejada na primeira entrada.
- **Publicação:** estrutura mínima na `main` desde `a44e5b5`.

## Terceira entrada — 11/12/2026 às 16:55 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Escopo:** CI com um job no GitHub Actions para push, pull request e disparo manual. O job instala SDK e Core em Python 3.12, roda Ruff, compilação, pytest com cobertura e Gitleaks.
- **Incrementos futuros:** os sinalizadores de avaliação de agentes, RAG, Docker e integração começam desligados em `ci/features.json`.
- **Validação local:** actionlint, Ruff, compilação e quatro testes aprovados. Leitura dos quatro sinalizadores confirmada.
- **Proteção de merge:** o GitHub inicialmente recusou a configuração enquanto o repositório era privado. Após a mudança para público, a proteção foi habilitada. O check `Validate Adaptive Harness` é obrigatório.


## Quarta entrada — 11/12/2026 às 17:01 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Proteção da main:** após o repositório passar a público, o check `Validate Adaptive Harness` foi configurado como obrigatório para merge via pull request.
- **Gate de ingestão:** a etapa `Run ingestion persistence tests` do CI fica desativada com `ingestion: false` em `ci/features.json`. As verificações existentes continuam obrigatórias.
- **Ativação:** quando houver gravação, adicionar os testes em `tests/ingestion/` e definir `ingestion: true` na mesma entrega. A suíte deve verificar a persistência de arquivos aceitos, a ausência de registros após rejeição e a ausência de escrita parcial visível após falha. Se a opção for ativada sem testes, o pytest falha.
- **Publicação:** a preparação do gate de ingestão foi enviada junto com o golden dataset na branch `ci/ingestion-golden-retrieval`, no [PR #1](https://github.com/RenanNB360/Adaptive-Harness/pull/1). Os dois gates têm sinalizadores independentes.


## Quinta entrada — 11/12/2026 às 17:10 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Dataset:** oito perguntas em `tests/fixtures/rag_golden.jsonl` e um corpus sintético em `tests/fixtures/rag_documents.jsonl`. A relevância é binária e registrada por ID de documento.
- **Métricas:** o avaliador em `ci/retrieval_metrics.py` registra as médias por pergunta de Recall@3, MRR@3, Precision@3 e nDCG@3. O MRR considera o primeiro acerto no top 3. A precisão usa três posições no denominador, inclusive quando o retriever devolve menos resultados.
- **Regra de aprovação:** todas as perguntas precisam recuperar ao menos um documento relevante entre as três primeiras posições. O log indica os IDs das perguntas que falharam. As quatro médias ficam disponíveis para diagnóstico.
- **Ativação:** manter `rag: false` até existir retrieval. Na entrega do retriever, adicionar em `tests/rag/` um teste que indexe o corpus e chame `run_golden_gate(fixture, retrieve)` com a busca real. A função `retrieve(query, limit)` deve devolver os IDs de documento ordenados. Ativar `rag: true` junto com esse teste. As fixtures e os cálculos já são validados na suíte padrão.
- **Validação local:** oito testes passaram, além de Ruff e actionlint. A busca real será validada quando o retriever estiver disponível.

# Diário de bordo — Adaptive Harness

## Primeira entrada — 11/12/2026 às 16:43 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex
- **Modelo:** GPT-6
- **Estado:** planejamento registrado. A implementação e a publicação ainda estão pendentes.

### 1. Estrutura mínima do projeto

| Caminho | O que entra na Etapa 00 |
|---|---|
| `README.md` | Objetivo do projeto e comandos para preparar o ambiente, instalar os pacotes e rodar as verificações. |
| `pyproject.toml` e `ruff.toml` | Python 3.12 como versão de referência, dependências de desenvolvimento, descoberta dos testes e configuração central do Ruff. |
| `sdk/` | Pacote instalável com `pyproject.toml`, `src/harness_sdk/__init__.py` e `tests/test_import_sdk.py`. |
| `core/` | Pacote instalável com `pyproject.toml`, `src/harness_core/__init__.py` e `tests/test_import_core.py`. O Core poderá depender dos contratos públicos do SDK. |
| `tests/architecture/test_dependency_direction.py` | Verifica a direção das dependências, incluindo a independência do SDK em relação ao Core e do Core em relação às implementações concretas das features. |
| `docs/adr/` e `docs/implementation/` | Registro das decisões iniciais de empacotamento e Python, além das evidências da Etapa 00. |
| `.gitignore` | Exclui arquivos locais gerados pelo ambiente. `agent-docs/` é versionada para acompanhar o clone nas duas máquinas. |

As pastas dos próximos módulos entram conforme o roteiro avança. O destino previsto da publicação é [RenanNB360/Adaptive-Harness](https://github.com/RenanNB360/Adaptive-Harness).

### 2. CI obrigatório desde a primeira entrega

- Criar `.github/workflows/ci.yml` com um job em runner hospedado pelo GitHub, acionado em push, pull request e execução manual.
- Instalar `sdk/` e `core/` em modo editável no Python 3.12 e executar Ruff (lint e formatação), compilação de sintaxe, pytest para os testes de ambos os pacotes e de arquitetura, e Gitleaks para detectar segredos.
- Criar `ci/features.json` com `agent_eval`, `rag`, `docker` e `integration` inicialmente em `false`. Ativar cada verificação junto com a funcionalidade e seus testes. A integração depende de Docker.
- Configurar o check do CI como obrigatório antes do merge na `main`. O check de push valida o commit depois que o GitHub o recebe.
- Usar os logs do GitHub Actions para resultados e falhas. As avaliações automáticas iniciais usam dados locais e determinísticos.

### 3. Gate de ingestão quando houver persistência

- Validar o tipo, o tamanho e a legibilidade do arquivo, além dos metadados obrigatórios, antes de persistir o arquivo ou seus derivados.
- Retornar um motivo claro para a rejeição e testar que arquivos inválidos deixam zero registros persistidos.
- Testar que um arquivo válido é armazenado com os metadados esperados e que uma falha durante a persistência não deixa uma ingestão parcial visível.

### 4. Golden dataset como gate quando houver retrieval

- Criar `tests/fixtures/rag_golden.jsonl` com **8 perguntas** sobre documentos sintéticos pequenos. Cada linha contém `id`, `query` e `relevant_document_ids`.
- Cobrir 5 perguntas diretas, 2 paráfrases e 1 caso com termos parecidos em documentos diferentes.
- Executar a ingestão e a busca em ambiente de teste com fixtures determinísticas, usando um embedder falso ou vetores pequenos pré-calculados. Calcular **Recall@3** e **MRR** e registrar os resultados no log do CI.
- Exigir que **cada uma das oito perguntas** recupere pelo menos um documento esperado entre os três primeiros resultados. Se alguma falhar, o CI falha e indica o ID da pergunta.

### Sequência de implementação

1. Criar e validar a estrutura mínima da Etapa 00.
2. Adicionar o CI na mesma entrega inicial e torná-lo obrigatório para merge na `main`.
3. Introduzir o gate de ingestão junto com a persistência.
4. Ativar o golden dataset e seu gate no CI quando o retrieval estiver disponível.

### Referências locais

- [Arquitetura e roteiro consolidados](HARNESS_PLATFORM_CONSOLIDATED.md)
- [CI incremental com GitHub Actions](agent_harness_ci_github_actions.md)


## Segunda entrada — 11/12/2026 às 16:50 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Escopo:** estrutura mínima da Etapa 00, com empacotamento, testes de importação e de dependências, configurações de desenvolvimento e licença PolyForm Noncommercial 1.0.0.
- **Validação:** Ruff e quatro testes passaram em Python 3.12.16. Consulte o [registro da Etapa 00](../docs/implementation/00-estrutura-minima.md).
- **Decisão de versionamento:** incluir `agent-docs/` no repositório para que os documentos acompanhem os clones nas duas máquinas. Esta decisão substitui a exclusão planejada na primeira entrada.
- **Próximo incremento:** CI mínimo, seguido pelos contratos do SDK.

## Terceira entrada — 11/12/2026 às 16:55 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Codex (GPT-6).
- **Escopo:** CI com um job no GitHub Actions para push, pull request e disparo manual. O job instala SDK e Core em Python 3.12, roda Ruff, compilação, pytest com cobertura e Gitleaks.
- **Incrementos futuros:** os sinalizadores de avaliação de agentes, RAG, Docker e integração começam desligados em `ci/features.json`.
- **Validação local:** actionlint, Ruff, compilação e quatro testes aprovados. Leitura dos quatro sinalizadores confirmada.
- **Proteção de merge:** o GitHub recusou o acesso à proteção da `main` no plano atual para o repositório privado. O workflow pode rodar normalmente. Exigir a aprovação do check `Validate Adaptive Harness` antes do merge depende de habilitar proteção de branch para esse repositório.

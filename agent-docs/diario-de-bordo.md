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


## Sexta entrada — 15/12/2026 às 10:40 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Claude (Sonnet 5.5).
- **Escopo:** correção das pendências da [auditoria da Etapa 00](../docs/implementation/auditoria-etapa-00.md) e migração do ambiente para o uv. Branch `chore/etapa-00-hardening`, ainda sem commit.
- **Ambiente:** a raiz virou um workspace uv (`sdk` e `core`), com `uv.lock` versionado, `.python-version` 3.12 e `.venv/` gerenciado pelo uv. O `.venv` antigo (Python 3.14, vazio) foi removido. O CI usa `astral-sh/setup-uv` fixado por SHA e `uv sync --locked`.
- **Tipagem:** mypy estrito sobre `sdk/`, `core/`, `tests/` e `ci/`, também no CI. Os pacotes publicam `py.typed`.
- **Core e SDK:** `harness-core` declara `harness-sdk` como dependência. O teste de arquitetura passou a aceitar só biblioteca padrão e a lista de permissões, bloquear importações dinâmicas, conferir os metadados e falhar sem arquivos analisados. O próprio verificador tem casos de teste.
- **pytest:** `pythonpath = ["."]` corrige o `pytest` puro, e os marcadores `integration`, `e2e`, `external` e `performance` foram registrados.
- **Documentação:** ADR 0002, registro da Etapa 00 completo e README atualizado. A localização de `agent-docs/` agora consta no ADR.
- **Validação local:** Ruff, formatação, mypy e 19 testes aprovados com `uv run` e com `pytest` puro. O workflow não foi executado no GitHub nem validado com actionlint (não instalado); falta ver a primeira execução no PR.


## Sétima entrada — 15/12/2026 às 11:35 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Claude (Sonnet 5.5, `claude-sonnet-5-5`).
- **Escopo:** decisões do dono do repositório sobre as pendências levantadas na auditoria da Etapa 00. Tudo na branch `chore/etapa-00-hardening`, ainda sem commit. As entradas anteriores não foram alteradas.
- **Decisões registradas no [ADR 0003](../docs/adr/0003-escopo-politicas-e-qualidade.md):**
  - Projeto pessoal e não comercial, licença PolyForm Noncommercial 1.0.0. **Nenhuma contribuição externa é aceita.**
  - Somente Python 3.12, sem suporte a múltiplas versões.
  - Ferramentas de desenvolvimento com versões exatas e documentadas: actionlint-py 1.7.12.25, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.7, setuptools 84.2.1.
  - `uv.lock` versionado e atualizado só manualmente; sem bot de atualização.
  - `.github/` e `ci/` passam a fazer parte da estrutura oficial.
  - Testes sempre com dublês, sem rede, API ou serviço externo.
  - Cobertura mínima de 90%.
- **Código e configuração alterados:**
  - `pyproject.toml`: versões do grupo `dev` fixadas com `==`; `setuptools` e `actionlint-py` adicionados; `[tool.coverage]` com `fail_under = 90` sobre `harness_sdk`, `harness_core` e `ci`; `testpaths` com `tests/packaging` e `tests/test_network_guard.py`; `conftest.py` incluído no mypy.
  - `uv.lock` regenerado com as dependências novas.
  - `conftest.py` novo: bloqueia sockets em todo teste que não seja marcado `integration` ou `external`.
  - `tests/test_network_guard.py` novo, com 2 testes do bloqueio de rede.
  - `tests/packaging/test_wheels.py` novo, com 6 testes: constrói os wheels do SDK e do Core sem isolamento de build e sem rede, compara o conteúdo com `src/`, confere exclusão de testes, metadados e a dependência do Core no SDK, e instala os wheels em um ambiente limpo importando fora do repositório. Verifiquei por mutação que um arquivo de dados fora do empacotamento faz o teste falhar.
  - `.github/workflows/ci.yml`: nova etapa `actionlint`; pytest com `--cov` usando a configuração do `pyproject.toml`.
- **Documentação alterada:**
  - `docs/adr/0003-escopo-politicas-e-qualidade.md` (novo) e `CONTRIBUTING.md` (novo, informa que não há contribuições).
  - `docs/adr/0002-ambiente-uv-lock-e-tipagem.md`: duas frases ajustadas (limite de Python e versões exatas).
  - `README.md`: comando do actionlint, política de versões fixas, cobertura e testes dublados, seção de contribuições e link do ADR 0003.
  - `agent-docs/HARNESS_PLATFORM_CONSOLIDATED.md`: nota de atualização no início; árvore da seção 1.1 e estrutura mínima da 1.2 com `.github/`, `ci/`, `agent-docs/`, `uv.lock`, `LICENSE` e `CONTRIBUTING.md`; linhas de Python, ambiente e tipagem decididas; política de cobertura e testes dublados; comandos de rotina com uv; licença na seção 24; objetivo 9 sem contribuições externas.
  - `agent-docs/agent_harness_ci_github_actions.md`: exemplos trocados de pip para uv (`astral-sh/setup-uv`, `uv sync --locked`, `uv run`), grupo `dev` fixado e etapa de actionlint na ordem de adoção.
  - `agent-docs/arquitetura-atual-e-decisoes-pendentes.md` (novo): resumo do que foi feito e do que falta decidir, atualizado com estas decisões.
  - `docs/implementation/00-estrutura-minima.md` e `docs/implementation/auditoria-etapa-00.md`: atualizados com estes resultados.
- **Validação local:** Ruff, formatação, mypy, actionlint e 27 testes aprovados com cobertura de 95,35% (mínimo de 90%); `uv lock --check` sem pendências. O workflow ainda não rodou no GitHub.
- **Fora do repositório:** o uv 0.13.15 foi instalado em `~/.local/share/uv-bootstrap` com link em `~/.local/bin/uv`. Bloquear pull requests de terceiros é uma configuração do GitHub (Settings) que não foi alterada.


## Oitava entrada — 15/12/2026 às 16:25 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Claude (Sonnet 5.5, `claude-sonnet-5-5`).
- **Escopo:** planejamento e implementação da Etapa 01 (contratos fundamentais do SDK). Trabalho na branch local `chore/etapa-00-hardening`, sem criar branch nova, a pedido do dono do repositório. As entradas anteriores não foram alteradas.
- **Contexto desde a sétima entrada:** a Etapa 00 foi integrada na `main` pelo PR #2 (`dbb9d5a`) com o CI verde. O dono desativou os pull requests nas configurações do GitHub e vai limitar as interações a colaboradores.
- **Decisões registradas (documentos novos):**
  - Plano: `agent-docs/etapa-01-contratos-fundamentais-sdk.md`.
  - ADR 0004 (contratos do SDK): `dataclass(frozen=True)` e `Protocol`, nenhuma dependência externa, `side_effect` `read_only`/`write`, `HealthReport` `healthy`/`degraded`/`unavailable`, `scope` como lista de chaves, limites do erro (2.048 / 20 / 64 / 1.024 / 16 KiB), rejeição de excessos com `INVALID_INPUT`, exceções tipadas por código.
  - ADR 0005 (tratamento de erros): fica no Gateway de Invocação (Etapa 10), com mensagens predefinidas, truncamento `…[truncado]`, tabela de classificação, logging padrão sanitizado e resposta de emergência fixa.
  - Documento mestre: nota na Etapa 10 sobre o tratamento de erros.
- **Implementação (TDD, uma fatia por vez):** `harness_sdk` ganhou `errors.py`, `_validation.py`, `models/` (identificadores, versões, descritores, envelope) e `contracts/` (ciclo de vida, registro, tratador de invocação e política), com API pública explícita em `__init__.py`. Novo teste de arquitetura `tests/architecture/test_sdk_contract_boundaries.py` (sem frameworks de IA e sem cópias de classes do SDK no Core).
- **Valores que escolhi onde as decisões não fixavam:** `HealthReport.detail` e `PolicyDecision.reason` até 256 caracteres; restrição de versão até 64 caracteres; profundidade JSON até 32. Estão em `docs/implementation/01-contratos-fundamentais-sdk.md` para revisão.
- **Validação local:** Ruff, formatação, mypy estrito, actionlint e 305 testes aprovados, cobertura de 99,34%. Uma mutação no Core (importar `openai` e copiar `ModuleDescriptor`) derrubou três testes de arquitetura, como esperado.
- **Documentação alterada:** `docs/implementation/01-contratos-fundamentais-sdk.md` (novo), status do ADR 0004, status do plano da Etapa 01 e README.
- **Pendências:** o CI desta etapa ainda não rodou no GitHub. A revisão de código (`code-review`) e o commit foram feitos em seguida na mesma sessão. O arquivo `agent-docs/arquitetura-atual-e-decisoes-pendentes.md` aparece como apagado no Git e não foi tocado.


## Nona entrada — 15/12/2026 às 16:50 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Claude (Sonnet 5.5, `claude-sonnet-5-5`).
- **Escopo:** revisão de código da Etapa 01 (padrões e spec, em paralelo) e correções antes do commit. As entradas anteriores não foram alteradas.
- **Corrigido:** `ValueError` vazando com inteiros gigantes em `StructuredError` e em `Version`/`VersionConstraint` (agora `INVALID_INPUT`; componentes de versão até 2³¹−1 e texto até 32 caracteres); `assert isinstance` usado como validação, trocado por `frozen_mapping`; `reject` unificado em `errors.py`; nomes de campo mais específicos no envelope; renomeada uma variável `copy` que sombreava o módulo da biblioteca padrão.
- **Testes acrescentados ou removidos:** fronteira exata de 16 KiB (aceita 16.384 bytes, rejeita 16.385), rejeição sem repetir o valor em chave, valor, número de entradas e tamanho total, ausência de `retryable` em todas as exceções tipadas, inteiros gigantes; removido um teste tautológico da API pública.
- **Validação local:** Ruff, formatação, mypy estrito, actionlint e 322 testes aprovados, cobertura de 99,18%; `pytest` puro também passa.
- **Deixado como julgamento** (registrado em `docs/implementation/01-contratos-fundamentais-sdk.md`): repetição entre os `from_dict`, `cast` e `# type: ignore` neles, tamanho de `descriptors.py` e `errors.py`, e a reatribuição de `HarnessError.code` na instância.
- **Commit:** feito na branch local `chore/etapa-00-hardening`, sem criar branch nova e sem publicar (nenhum `push`). O arquivo `agent-docs/arquitetura-atual-e-decisoes-pendentes.md`, que aparece como apagado, não foi incluído.


## Décima entrada — 15/12/2026 às 16:27 (America/Sao_Paulo, UTC−03:00)

- **Autoria:** Claude (Sonnet 5.5, `claude-sonnet-5-5`).
- **Escopo:** nova rodada de revisão de código da Etapa 01, verificações completas e publicação em branch própria. As entradas anteriores não foram alteradas.
- **Correção de registro:** a nona entrada traz o horário 16:50 por engano. O horário real era por volta de 16:25. Ela foi mantida como estava, de acordo com a regra de não reescrever entradas anteriores.
- **Revisão de código (padrões e spec, em paralelo):** sem violação rígida de padrões. Corrigido: `ContractId` aceitava hífen no fim (`a-.v1`), com teste novo (falhou antes da correção); rótulo de erro enganoso quando um texto não codificável estava em `details`, com teste novo. Ficam como julgamento: repetição entre os `from_dict`, `cast` e `# type: ignore` neles, regras de validação além do plano (listadas no registro da etapa), DTOs com mapas não hasheáveis e dublês dos testes de contrato que só provam conformidade estrutural.
- **Verificações:** Ruff, formatação, mypy estrito, actionlint, `uv lock --check` e 326 testes aprovados com cobertura de 99,18% (mínimo de 90%, sem necessidade de ampliar); `pytest` puro também passa.
- **Publicação:** branch nova a partir de `origin/main`, com um único commit da Etapa 01. O nome usa `HH-MM` no lugar de `HH:MM`, porque dois-pontos não são válidos em nomes de branch do Git. O arquivo `agent-docs/arquitetura-atual-e-decisoes-pendentes.md`, que aparece como apagado, não foi incluído.

# Arquitetura: feito até agora e falta decidir

**Data:** 15/12/2026 | **Autoria:** Claude (Sonnet 5.5) | **Base:** `main` em `19e453b` mais a branch `chore/etapa-00-hardening`, com as mudanças ainda sem commit.

**Atualizado em 15/12/2026 às 11:35** com as decisões do ADR 0003.

Arquitetura-alvo: [HARNESS_PLATFORM_CONSOLIDATED.md](HARNESS_PLATFORM_CONSOLIDATED.md) (CONSOL). Histórico: [diário de bordo](diario-de-bordo.md).

## FEITO ATÉ AGORA

### Etapa do roteiro
- Etapa 00 concluída (estrutura mínima e ambiente). Auditoria em [auditoria-etapa-00.md](../docs/implementation/auditoria-etapa-00.md); pendências 1 a 9 resolvidas na branch `chore/etapa-00-hardening`.
- Nenhuma outra etapa (01 a 47) foi iniciada.

### Pacotes
- `harness-sdk` e `harness-core` criados, instaláveis, **vazios** (só `__init__.py` e `py.typed`).
- Core declara `harness-sdk` como dependência. SDK não depende de nada do projeto.
- Setuptools (`>=77`) com layout `src`. Raiz do repositório não é instalável.

### Ambiente e ferramentas
- uv com workspace (`sdk`, `core`), `uv.lock` versionado e `.python-version` 3.12. Raiz limitada a `>=3.12,<3.13`.
- Ruff para lint e formatação (`ruff.toml`).
- mypy estrito sobre `sdk/`, `core/`, `tests/` e `ci/`.
- Versões exatas das ferramentas de desenvolvimento (actionlint-py 1.7.12.25, mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0, ruff 0.17.7, setuptools 84.2.1); `uv.lock` atualizado só manualmente.
- Cobertura mínima de 90% (`fail_under`), medida sobre `harness_sdk`, `harness_core` e `ci`; hoje 95,35%.
- `conftest.py` bloqueia rede em todo teste; todos os testes são dublados.
- pytest com `--strict-markers`, `--import-mode=importlib`, `pythonpath = ["."]` e marcadores `integration`, `e2e`, `external`, `performance` registrados.

### Testes (27 passando)
- 2 de importação, um por pacote.
- 13 de arquitetura: só biblioteca padrão e lista de permissões por pacote, bloqueio de importação dinâmica, conferência das dependências declaradas, falha se não houver arquivos analisados, e 9 casos do próprio verificador.
- 4 de avaliação de retrieval.
- 6 de wheel: constrói SDK e Core, compara com `src/`, confere metadados e instala em ambiente limpo.
- 2 do bloqueio de rede.

### CI (GitHub Actions)
- Um job, `Validate Adaptive Harness`, com ações fixadas por SHA: uv, Ruff, mypy, actionlint, compilação, pytest com cobertura mínima e Gitleaks.
- `main` protegida: o check é obrigatório para merge, inclusive para administradores.
- Gates desativados em `ci/features.json` (`agent_eval`, `ingestion`, `rag`, `docker`, `integration`), cada um ativado junto com seus testes.
- Avaliador de retrieval pronto (`ci/retrieval_metrics.py`: Recall, MRR, Precision e nDCG @3) e golden dataset com 8 perguntas e corpus sintético. Falta só o retriever real.

### Decisões registradas
- ADR 0001: Python 3.12, setuptools com layout `src`, pacotes independentes.
- ADR 0002: uv e lock, mypy estrito, direção Core → SDK testada, convenções do pytest, `agent-docs/` no lugar do documento mestre na raiz.
- ADR 0003: projeto pessoal, sem contribuições externas, Python 3.12 único, versões fixas, lock manual, `.github/` e `ci/` na estrutura oficial, testes dublados, cobertura de 90%, teste de wheel e actionlint.
- Licença PolyForm Noncommercial 1.0.0, também corrigida no documento mestre. `CONTRIBUTING.md` informa que não há contribuições.
- Documento de CI atualizado de pip para uv.
- `agent-docs/` versionada para os clones nas duas máquinas.

## FALTA DECIDIR

### Pendências do repositório
- Licenças das dependências de terceiros, quando entrarem as primeiras.
- Bloquear pull requests de terceiros no GitHub (Settings). Não foi alterado por mim.

### Decisões abertas da especificação (CONSOL seção 24)

| Tema | Ponto de partida do CONSOL | Fechar até |
|---|---|---|
| Contratos: `Protocol`, dataclass ou Pydantic | `Protocol` para portas, dataclass para valores internos, Pydantic para DTOs de fronteira | **Etapa 01**, antes de começar. Se entrar Pydantic, a lista de permissões do teste de arquitetura muda. |
| Telemetria básica no SDK | API estável no SDK, OpenTelemetry como implementação | Etapa 02 |
| Manifestos e JSON Schema | TOML via `tomllib`, JSON Schema para contratos serializados | Etapa 03 |
| Descoberta de plugins | Entry points mais catálogo estático de manifestos | Etapas 04 e 05 |
| Onde vivem os módulos funcionais | Pacotes do workspace (`features/*`) ou pacotes externos | Antes da Etapa 13. Altera os membros do workspace e a regra do teste de arquitetura. |
| Policy engine e autenticação | Interfaces e enforcement mínimo; perfil pessoal ou multi-tenant | Etapas 09 e 22 |
| Model Gateway real | LiteLLM como candidato | Etapa 19 |
| Primeiro embedding | Modelo multilíngue, português e inglês | Etapa 25 |
| Primeiro banco vetorial | Um adapter, Qdrant como candidato | Etapa 26 |
| Sandbox | Serviço de isolamento separado, com threat model | Etapa 33 |
| Framework HTTP | FastAPI com OpenAPI | Etapa 36 |
| Transportes | HTTP primeiro; gRPC e mensageria sob demanda | Etapas 36 e 43 |
| Estado durável | SQLite local, storage apropriado em produção | Etapa 42 |
| Concorrência | Execução sequencial no MVP, async encapsulado nos adapters | Etapa 43, com medições |
| Nuvem | Cloud Run ou ECS/Fargate | Etapa 45 |

### Decisões que a Etapa 01 vai forçar
- Como separar capacidade, ferramenta exposta ao modelo e serviço interno nos tipos.
- Quais códigos de erro estáveis adotar.
- Política de versionamento dos contratos.

### Verificação ainda aberta
- O CI com uv não rodou no GitHub. A primeira execução, no pull request da branch `chore/etapa-00-hardening`, é a validação real.

Os números de etapa da tabela seguem o índice do CONSOL e merecem conferência quando cada etapa começar.

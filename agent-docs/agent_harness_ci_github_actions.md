# CI incremental para um Agent Harness com GitHub Actions

> **Objetivo:** validar cada `git push` usando somente GitHub Actions e ferramentas gratuitas, sem servidor permanente, sem runner próprio, sem API paga de LLM, sem modelo local de embeddings e sem banco ou dashboard persistente.
>
> **Atualização (15/12/2026):** o repositório real usa **uv** com `uv.lock` (ADR 0002), não pip. Os exemplos de `pyproject.toml` e do workflow abaixo foram ajustados para uv. O workflow efetivo está em `.github/workflows/ci.yml`.
>
> **Premissa do exemplo:** projeto Python. Os nomes das pastas, comandos e portas devem ser ajustados conforme a estrutura real do harness.

## 1. Arquitetura escolhida

O pipeline usa **um único job em um runner hospedado pelo GitHub**. O job executa as verificações em sequência e encerra. Quando uma funcionalidade ainda não existe, seu teste permanece desabilitado por um sinalizador explícito. Quando ela é implementada, o sinalizador é ativado e o CI passa a exigir seus testes.

```text
Máquina pessoal ─┐
                 ├── git push ──> GitHub Repository
Máquina empresa ─┘                       │
                                        ▼
                              GitHub Actions (runner temporário)
                                        │
                  ┌─────────────────────┼─────────────────────┐
                  ▼                     ▼                     ▼
             Code Quality         Agent Evaluation       Docker Validation
             Ruff / Pytest        Pytest / DeepEval      Docker Build / Compose
                  │                     │                     │
                  └─────────────────────┼─────────────────────┘
                                        ▼
                                Integration Tests
                                        │
                                        ▼
                         Logs no próprio GitHub Actions
                                        │
                                        ▼
                       Containers e runner são descartados
```

### O que este desenho não utiliza

- VM, VPS, servidor Docker ou computador pessoal ligado continuamente.
- Redis, PostgreSQL ou banco vetorial permanente.
- Dashboard externo ou plataforma de observabilidade hospedada.
- API de LLM para avaliar respostas.
- Modelo local de embeddings carregado no runner.
- Upload de relatórios ou artefatos do workflow.
- Deploy automático. Este documento cobre **CI**, não CD.

O Docker Compose poderá iniciar bancos e plugins temporários somente quando os testes de integração estiverem habilitados.

## 2. Limites e custo do GitHub Free

O runner `ubuntu-24.04` é uma máquina temporária. Para repositórios privados, o runner Linux padrão documentado possui 2 vCPUs, 8 GB de RAM e 14 GB de SSD. Para repositórios públicos, os runners padrão têm recursos maiores e o uso dos runners hospedados padrão é gratuito. Os valores e a política de cobrança podem mudar; consulte a documentação antes de ampliar o pipeline. [GitHub-hosted runners](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

No GitHub Free, repositórios privados recebem uma franquia mensal de computação incluída (atualmente expressa em valor monetário, não em uma quantidade fixa de minutos). O uso acima da franquia pode ser cobrado, salvo se houver um orçamento configurado para interromper o consumo ao atingir o limite. Para não ter cobrança inesperada, revise **Billing → Budgets and alerts** e habilite a interrupção do uso quando o orçamento for atingido. [Uso incluído por plano](https://docs.github.com/en/billing/reference/product-usage-included) · [Cobrança do Actions](https://docs.github.com/en/actions/concepts/billing-and-usage)

**Importante:** este desenho não usa serviço externo pago, mas o runner de um repositório privado consome a franquia do GitHub. Um repositório público tem execução padrão gratuita, porém o código fica público.

## 3. Organização mínima do repositório

```text
.
├── .github/
│   └── workflows/
│       └── ci.yml
├── ci/
│   └── features.json
├── src/
│   └── agent_harness/
├── tests/
│   ├── unit/
│   ├── agent/
│   ├── rag/
│   ├── integration/
│   └── fixtures/
├── compose.ci.yaml          # adicionar quando Docker/integração existir
├── Dockerfile               # adicionar quando a primeira imagem existir
└── pyproject.toml
```

As pastas `agent`, `rag` e `integration` podem começar sem testes. Os sinalizadores em `ci/features.json` impedem que o workflow tente executar funcionalidades ainda não implementadas.

### 3.1. Sinalizadores incrementais

Crie `ci/features.json`:

```json
{
  "agent_eval": false,
  "rag": false,
  "docker": false,
  "integration": false
}
```

Ative cada opção somente quando a funcionalidade e seus testes estiverem prontos:

| Sinalizador | Quando ativar | O que passa a ser executado |
|---|---|---|
| `agent_eval` | Quando houver execução de agente e testes de ferramentas | Testes determinísticos do agente e DeepEval, se utilizado |
| `rag` | Quando houver retriever implementado | Testes de recuperação e métricas sobre IDs dos documentos |
| `docker` | Quando houver `Dockerfile` e `compose.ci.yaml` | Validação do Compose e build das imagens de CI |
| `integration` | Quando os serviços de teste tiverem healthchecks e testes de integração | Sobe a stack temporária, testa e derruba tudo |

`integration` depende de `docker`. Se o sinalizador estiver ativo, o arquivo `compose.ci.yaml` precisa existir e conter os serviços necessários.

## 4. Dependências Python

Exemplo de configuração mínima em `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "agent-harness"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = []

[project.optional-dependencies]
agent-eval = [
    "deepeval",
]

[dependency-groups]
dev = [
    "ruff==0.17.7",
    "pytest==9.2.0",
    "pytest-cov==7.1.0",
]

[tool.setuptools.packages.find]
where = ["src"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "S"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra --tb=short"
```


O extra `agent-eval` é instalado apenas quando `agent_eval` estiver habilitado. Assim, o pacote DeepEval não é baixado nos primeiros pushes.

> As dependências de desenvolvimento ficam no grupo `dev` (PEP 735) e são instaladas por `uv sync --locked` a partir do `uv.lock` versionado. O exemplo do workflow abaixo pressupõe um `pyproject.toml` e um `uv.lock` válidos.

## 5. Workflow principal: `.github/workflows/ci.yml`

Este é o workflow de referência. Ele executa um único job sequencial para evitar criar vários runners independentes. Não há etapa de cache, upload de artefato ou persistência de relatórios.

```yaml
name: Agent Harness CI

on:
  push:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read
  pull-requests: read

concurrency:
  group: agent-harness-ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  ci:
    name: Validate Agent Harness
    runs-on: ubuntu-24.04
    timeout-minutes: 25

    steps:
      - name: Checkout repository
        uses: actions/checkout@v7
        with:
          # Gitleaks usa o histórico do Git para procurar segredos já commitados.
          fetch-depth: 0

      - name: Set up uv
        uses: astral-sh/setup-uv@v10
        with:
          python-version: "3.12"
          enable-cache: false

      - name: Read feature flags
        id: features
        shell: bash
        run: |
          test -f ci/features.json || {
            echo "Arquivo ci/features.json não encontrado."
            exit 1
          }

          echo "agent_eval=$(jq -r '.agent_eval // false' ci/features.json)" >> "$GITHUB_OUTPUT"
          echo "rag=$(jq -r '.rag // false' ci/features.json)" >> "$GITHUB_OUTPUT"
          echo "docker=$(jq -r '.docker // false' ci/features.json)" >> "$GITHUB_OUTPUT"
          echo "integration=$(jq -r '.integration // false' ci/features.json)" >> "$GITHUB_OUTPUT"

          if [[ "$(jq -r '.integration // false' ci/features.json)" == "true" && \
                "$(jq -r '.docker // false' ci/features.json)" != "true" ]]; then
            echo "integration=true exige docker=true."
            exit 1
          fi

      - name: Install locked project and development dependencies
        run: uv sync --locked

      # -------------------------
      # 1. CODE QUALITY
      # -------------------------

      - name: Ruff lint
        run: uv run ruff check --output-format=github .

      - name: Ruff format check
        run: uv run ruff format --check .

      - name: Python syntax compilation
        run: uv run python -m compileall -q src tests

      - name: Unit tests
        run: uv run pytest -q tests/unit --cov=agent_harness --cov-report=term-missing

      # Verificação de segredos. Para repositório de conta pessoal, a Action
      # não exige GITLEAKS_LICENSE. Em contas de organização, consulte a licença.
      - name: Gitleaks secret scan
        uses: gitleaks/gitleaks-action@v3
        env:
          GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}
          GITLEAKS_ENABLE_COMMENTS: "false"
          GITLEAKS_ENABLE_UPLOAD_ARTIFACT: "false"
          GITLEAKS_ENABLE_SUMMARY: "false"

      # -------------------------
      # 2. AGENT EVALUATION
      # -------------------------

      - name: Install DeepEval (only when enabled)
        if: steps.features.outputs.agent_eval == 'true'
        run: uv sync --locked --extra agent-eval

      - name: Run deterministic agent tests
        if: steps.features.outputs.agent_eval == 'true'
        run: uv run pytest -q tests/agent

      # -------------------------
      # 3. RAG / RETRIEVAL (OPTIONAL)
      # -------------------------

      - name: Run offline retrieval regression tests
        if: steps.features.outputs.rag == 'true'
        run: uv run pytest -q tests/rag

      # -------------------------
      # 4. DOCKER VALIDATION
      # -------------------------

      - name: Validate Docker Compose configuration
        if: steps.features.outputs.docker == 'true'
        run: docker compose -f compose.ci.yaml config --quiet

      - name: Build CI Docker images
        if: steps.features.outputs.docker == 'true'
        run: docker compose -f compose.ci.yaml build

      # -------------------------
      # 5. INTEGRATION TESTS
      # -------------------------

      - name: Start temporary integration environment
        if: steps.features.outputs.integration == 'true'
        run: |
          docker compose -f compose.ci.yaml up \
            --detach \
            --wait \
            --wait-timeout 90

      - name: Run integration tests
        if: steps.features.outputs.integration == 'true'
        env:
          BASE_URL: http://127.0.0.1:8000
          DATABASE_URL: postgresql://harness_test:harness_test@127.0.0.1:5432/harness_test
          REDIS_URL: redis://127.0.0.1:6379/0
        run: uv run pytest -q tests/integration

      - name: Show Docker Compose logs on failure
        if: failure() && steps.features.outputs.integration == 'true'
        run: docker compose -f compose.ci.yaml logs --no-color || true

      - name: Stop and remove temporary containers and volumes
        if: always() && steps.features.outputs.docker == 'true'
        run: docker compose -f compose.ci.yaml down --volumes --remove-orphans || true
```

### Observações sobre esse workflow

- O workflow executa em `push`, `pull_request` e também pode ser disparado manualmente.
- `cancel-in-progress` cancela uma execução anterior da mesma branch quando chega um push novo, reduzindo minutos consumidos em pushes próximos.
- O runner é novo para cada job. Não existe dependência do computador usado para fazer o push.
- Não há `actions/cache` e não há `upload-artifact`: o pipeline não guarda cache de dependências nem relatórios.
- `fetch-depth: 0` permite ao Gitleaks examinar o histórico Git. Se o repositório crescer muito, reavalie essa escolha.
- Para conta pessoal, a Action do Gitleaks não exige chave de licença. Para repositórios pertencentes a uma organização, há uma licença gratuita específica a solicitar ao fornecedor.
- A Action do Gitleaks tem opções para desabilitar comentários, sumário e upload de artefato. O exemplo as desabilita para manter a saída no log.
- O exemplo pressupõe que `src/` e `tests/` existam desde o início e que haja pelo menos um teste em `tests/unit/`. Crie um teste de smoke real para evitar que o Pytest encerre com “no tests collected”.

## 6. Agent Evaluation sem API de LLM

A primeira versão do harness deve testar **contratos e comportamento determinístico**, não a qualidade semântica de respostas de um modelo real.

### O que testar

- O agente chamou a ferramenta esperada.
- Os argumentos enviados à ferramenta correspondem ao contrato.
- A saída de uma ferramenta respeita o schema esperado.
- O agente respeita limites de passos, timeout e tratamento de erros.
- O fluxo consegue ser executado com um `FakeLLM`/`MockLLM`, sem chamar provedor externo.

DeepEval pode ser usado para algumas avaliações determinísticas. Por exemplo, `ToolCorrectnessMetric` compara `tools_called` com `expected_tools`. **Não passe `available_tools`** nessa configuração: esse argumento habilita a avaliação por LLM sobre se a escolha da ferramenta foi a mais ótima. Use `include_reason=False` para evitar a geração de justificativas. Veja a [documentação oficial de Tool Correctness](https://deepeval.com/docs/metrics-tool-correctness).

Exemplo de teste para colocar em `tests/agent/test_tool_correctness.py` quando o agente já existir:

```python
from deepeval.metrics import ToolCorrectnessMetric
from deepeval.test_case import LLMTestCase, ToolCall


def test_agent_called_expected_tool() -> None:
    # No projeto real, estes dados vêm da execução do agente com FakeLLM.
    test_case = LLMTestCase(
        input="Localize o documento de políticas.",
        actual_output="Encontrei o documento de políticas.",
        tools_called=[ToolCall(name="search_documents")],
        expected_tools=[ToolCall(name="search_documents")],
    )

    metric = ToolCorrectnessMetric(
        threshold=1.0,
        include_reason=False,
        should_exact_match=True,
    )
    metric.measure(test_case)

    assert metric.score == 1.0
```

O DeepEval também oferece `JsonCorrectnessMetric`, classificada como métrica não-LLM: ela valida a saída contra um schema JSON fornecido. Use `include_reason=False` para que uma justificativa não acione avaliação adicional. [Documentação de JSON Correctness](https://deepeval.com/docs/metrics-json-correctness).

**Não incluir neste CI gratuito:** Faithfulness, Answer Relevancy, Task Completion ou outras métricas que precisem de LLM-as-a-judge. Elas exigem um modelo ou serviço de avaliação e não são necessárias para validar contratos do harness.

## 7. RAG / Retrieval Evaluation sem embeddings nem LLM

O sinalizador `rag` começa como `false`. Antes de implementar o retriever, essa etapa simplesmente não executa.

Quando existir recuperação, é possível validar a ordenação dos documentos sem fazer inferência de LLM ou gerar embeddings durante o CI. O teste compara os IDs recuperados com os IDs relevantes do golden dataset.

Exemplo de `tests/fixtures/rag_golden.jsonl`:

```json
{"id":"rag_001","query":"Como o agente recupera documentos?","relevant_document_ids":["doc_001","doc_003"],"k":5}
```

Exemplo de métricas determinísticas:

```python
def recall_at_k(relevant_ids: list[str], retrieved_ids: list[str], k: int) -> float:
    relevant = set(relevant_ids)
    if not relevant:
        raise ValueError("O caso de teste precisa ter ao menos um documento relevante.")
    return len(relevant.intersection(retrieved_ids[:k])) / len(relevant)


def precision_at_k(relevant_ids: list[str], retrieved_ids: list[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k precisa ser maior que zero.")
    relevant = set(relevant_ids)
    return sum(document_id in relevant for document_id in retrieved_ids[:k]) / k


def reciprocal_rank(relevant_ids: list[str], retrieved_ids: list[str]) -> float:
    relevant = set(relevant_ids)
    for position, document_id in enumerate(retrieved_ids, start=1):
        if document_id in relevant:
            return 1.0 / position
    return 0.0
```

Limitação importante: isso avalia **o resultado do retriever**. Não mede a qualidade semântica do modelo de embeddings. Para não carregar um modelo no runner, injete um embedder falso ou use vetores de teste pequenos e pré-calculados. Quando quiser avaliar o embedding model real, isso deve ser uma execução separada, não obrigatória em todo push.

## 8. Docker Compose temporário para integração

Quando o projeto tiver containers, crie um arquivo separado chamado `compose.ci.yaml`. Ele deve conter somente os serviços indispensáveis para os testes, não toda a stack de desenvolvimento local.

Exemplo ilustrativo para uma API Python que utiliza PostgreSQL e Redis:

```yaml
services:
  postgres:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: harness_test
      POSTGRES_USER: harness_test
      POSTGRES_PASSWORD: harness_test
    ports:
      - "127.0.0.1:5432:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U harness_test -d harness_test"]
      interval: 5s
      timeout: 3s
      retries: 10

  redis:
    image: redis:7-alpine
    ports:
      - "127.0.0.1:6379:6379"
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 5s
      timeout: 3s
      retries: 10

  harness-api:
    build:
      context: .
      dockerfile: Dockerfile
    environment:
      APP_ENV: test
      DATABASE_URL: postgresql://harness_test:harness_test@postgres:5432/harness_test
      REDIS_URL: redis://redis:6379/0
    ports:
      - "127.0.0.1:8000:8000"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    healthcheck:
      test:
        - CMD
        - python
        - -c
        - "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"
      interval: 5s
      timeout: 3s
      retries: 10
      start_period: 10s
```

Adapte o `Dockerfile`, o comando de inicialização, o endpoint `/health`, as portas e as variáveis ao seu projeto. Se um plugin MCP for um container separado, adicione-o como outro serviço, com `healthcheck` e dependências apropriadas.

O fluxo de integração é:

1. `docker compose config --quiet`: valida a configuração.
2. `docker compose build`: constrói as imagens.
3. `docker compose up -d --build --wait`: inicia a stack e aguarda os serviços ficarem saudáveis.
4. `pytest tests/integration`: testa as comunicações reais entre os componentes.
5. `docker compose logs`: em caso de falha, imprime os logs dos serviços.
6. `docker compose down --volumes --remove-orphans`: remove containers, redes e volumes temporários.

O `depends_on` com `condition: service_healthy` evita iniciar a API antes de PostgreSQL e Redis estarem prontos. Consulte a [documentação de healthchecks e ordem de inicialização do Compose](https://docs.docker.com/compose/how-tos/startup-order) e a [referência de `docker compose up --wait`](https://docs.docker.com/reference/cli/docker/compose/up/).

## 9. O que fica fora da primeira versão

| Ferramenta / capacidade | Decisão | Motivo |
|---|---|---|
| SonarQube Community Build em container temporário | **Não incluir no CI por push** | A recomendação oficial para uma instalação pequena é 2 cores, 4 GB de RAM e 30 GB de disco. O runner padrão tem 14 GB de SSD; portanto, a execução é pouco adequada para esse ambiente descartável. Ruff cobre lint e regras estáticas básicas sem servidor. |
| Trivy em todas as imagens a cada push | **Deixar para uma etapa futura/manual** | É útil para vulnerabilidades de dependências, imagens e configurações, mas baixa bases de vulnerabilidade e aumenta o tempo. Quando houver imagens estáveis, pode ser adicionado após o build, inicialmente para severidades HIGH/CRITICAL. |
| Ragas com LLM-as-a-judge | **Não incluir** | Métricas como Faithfulness e Answer Correctness podem exigir chamadas de modelo. Não atendem à restrição de não consumir API de LLM. |
| Embedding model local no runner | **Não incluir** | Download e inferência de modelo aumentam consumo de disco, memória e tempo. Usar doubles ou vetores pequenos pré-calculados nos testes iniciais. |
| Teste de carga / benchmark pesado | **Não incluir em todo push** | Pode consumir muitos minutos e produzir resultados instáveis em runner compartilhado. Deixar para execução manual, local ou futura. |
| Dashboard e histórico de avaliações | **Não incluir** | O requisito é diagnosticar falhas pelos logs da execução atual, sem uma plataforma de armazenamento. |

### Por que SonarQube ficou de fora?

O SonarQube Community Build é gratuito, mas o servidor precisa rodar durante a análise e a própria documentação recomenda 30 GB de disco para uma instalação pequena. Isso excede o SSD de 14 GB do runner padrão, inclusive no runner público padrão. Por isso, não recomendo iniciar esse servidor em todos os pushes. [Requisitos oficiais do SonarQube Community Build](https://docs.sonarsource.com/sonarqube-community-build/server-installation/server-host-requirements).

## 10. Logs e retenção

O pipeline não cria dashboard nem faz upload de relatórios. Para diagnosticar uma falha:

1. Abra o repositório no GitHub.
2. Entre em **Actions**.
3. Abra a execução com falha.
4. Expanda a etapa marcada em vermelho e leia a saída do terminal.
5. Se a falha ocorreu na integração, consulte também a etapa `Show Docker Compose logs on failure`.

Há uma distinção importante: o runner e os containers são temporários, mas o GitHub mantém os registros da execução e seus logs durante o período de retenção configurado. A documentação informa retenção padrão de 90 dias e permite configurar o período para 1 dia ou mais, conforme o tipo de repositório. Para aproximar o comportamento desejado, configure em **Settings → Actions → General → Check, workflow run, status, artifact and log retention** o menor período permitido (1 dia). Isso vale para novas execuções; não elimina registros antigos automaticamente. [Configuração oficial de retenção](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository).

Não existe uma opção para mostrar logs de falha na interface e, ao mesmo tempo, garantir retenção zero dos próprios registros do GitHub. A retenção mínima de 1 dia é o compromisso mais próximo do requisito.

## 11. Ordem de adoção

1. **Começar:** Ruff, mypy, actionlint, compilação de sintaxe Python, Pytest (cobertura mínima de 90%, tudo com dublês, sem rede) e Gitleaks.
2. **Quando o core do agente existir:** habilitar `agent_eval` e adicionar testes com FakeLLM/MockLLM. DeepEval pode ser instalado somente nessa fase.
3. **Quando o RAG existir:** habilitar `rag` e adicionar golden dataset com IDs de documentos e métricas determinísticas.
4. **Quando houver Dockerfile:** habilitar `docker` e validar/buildar as imagens necessárias.
5. **Quando houver integrações reais:** habilitar `integration`, subir somente os serviços necessários com Compose, executar os testes e derrubar a stack.

O CI acompanha o desenvolvimento: funcionalidades inexistentes são ignoradas explicitamente; quando uma funcionalidade é declarada como implementada, seus testes passam a ser obrigatórios.

---

## Referências oficiais

- [GitHub — GitHub-hosted runners e especificações](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)
- [GitHub — Billing and usage do Actions](https://docs.github.com/en/actions/concepts/billing-and-usage)
- [GitHub — Uso incluído por plano e orçamento para interromper consumo](https://docs.github.com/en/billing/reference/product-usage-included)
- [GitHub — Retenção de workflow runs, checks e logs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)
- [Ruff — Integração com GitHub Actions](https://docs.astral.sh/ruff/integrations/)
- [Gitleaks — GitHub Action e licença para contas pessoais](https://github.com/gitleaks/gitleaks-action)
- [DeepEval — Tool Correctness](https://deepeval.com/docs/metrics-tool-correctness)
- [DeepEval — JSON Correctness (métrica não-LLM)](https://deepeval.com/docs/metrics-json-correctness)
- [Docker — Compose startup order e healthchecks](https://docs.docker.com/compose/how-tos/startup-order)
- [Docker — `docker compose up --wait`](https://docs.docker.com/reference/cli/docker/compose/up/)
- [SonarQube Community Build — requisitos de servidor](https://docs.sonarsource.com/sonarqube-community-build/server-installation/server-host-requirements)
- [Trivy Action — GitHub](https://github.com/aquasecurity/trivy-action)

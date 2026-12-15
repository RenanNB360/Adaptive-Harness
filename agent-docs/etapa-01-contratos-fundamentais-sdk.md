# Etapa 01 — Contratos fundamentais do SDK

**Data:** 15/12/2026 | **Autoria:** Claude (Sonnet 5.5) | **Situação:** implementado em 15/12/2026, conforme este plano e as decisões da seção 5. Resultado e desvios em [docs/implementation/01-contratos-fundamentais-sdk.md](../docs/implementation/01-contratos-fundamentais-sdk.md).

**Fonte:** [HARNESS_PLATFORM_CONSOLIDATED.md](HARNESS_PLATFORM_CONSOLIDATED.md) (CONSOL): Etapa 01 da Parte II, seções 5.1, 5.3 e 5.4 da Parte I e seção 2.4 (gate de encerramento). O texto da Etapa 01 no CONSOL perdeu a numeração dos passos (os itens 3 a 5 aparecem soltos). Aqui os passos foram reorganizados sem mudar o conteúdo.

**Pré-requisito:** Etapa 00, concluída e integrada na `main`.

## 1. Objetivo

Entregar no pacote `harness-sdk` os **contratos públicos mínimos** que o restante da plataforma vai usar: identificadores, versões, descritores, interfaces (`Protocol`), envelope de invocação e erros estruturados. Tudo imutável, tipado, serializável e sem importar frameworks de IA.

**Critério de conclusão (CONSOL):** o SDK fornece contratos públicos mínimos e testados, e **não há cópias desses DTOs no Core**.

## 2. O que será implementado

### 2.1. Identificadores e versões (passo 1)

| Tipo | Formato | Exemplos |
|---|---|---|
| `ModuleId` | `[a-z][a-z0-9_]{1,63}` | `document_ingestion`, `retrieval_engine` |
| `CapabilityId` | dois ou mais segmentos `[a-z][a-z0-9_]*` separados por ponto, até 128 caracteres | `knowledge.retrieve`, `documents.ingest`, `vector.upsert` |
| `ContractId` | nome com letras minúsculas, dígitos e hífen, seguido de `.v<major>` | `retrieval.v1`, `document-ingestion.v1`, `vector-storage.v1` |
| `PermissionId` | mesmo formato do `CapabilityId` | `knowledge.read`, `documents.ingest` |
| `Version` | `MAJOR.MINOR.PATCH`, inteiros sem zero à esquerda, comparável e ordenável | `0.2.0` |
| `VersionConstraint` | cláusulas separadas por vírgula com `>=`, `>`, `<=`, `<`, `==`; versão parcial vale como `.0` | `>=1,<2`, `>=0.2,<0.3` |

- Os formatos seguem os exemplos do CONSOL (seções 5.1 a 5.3). Os contratos usam hífen nos exemplos (`document-ingestion.v1`), enquanto módulos usam sublinhado.
- Construir um identificador inválido falha com erro estruturado `INVALID_INPUT`. Não existe valor "vazio" ou "desconhecido".
- A comparação de versões e restrições usa só a biblioteca padrão, sem `packaging`. Versões com pré-lançamento ficam fora desta etapa.

### 2.2. Descritores (passo 1)

Todos são valores imutáveis, com validação no construtor.

- **`DependencyRequirement`:** `capability`, `contract`, `version_constraint`, `optional` (padrão `False`). Corresponde a `[[requires]]` do manifesto (CONSOL 5.2).
- **`CapabilityDescriptor`:** `id`, `module_id`, `contract`, `description`, `kind`, `input_schema` (mapa JSON), `output_schema_ref` (texto opcional), `side_effect`, `permission`, `scope`, `expose_to_agent`, `timeout_ms`. Corresponde ao descritor da seção 5.3.
- **`ModuleDescriptor`:** `id`, `version`, `display_name`, `description`, `category`, `provides` (tupla de `CapabilityDescriptor`), `requires` (tupla de `DependencyRequirement`).

Regras de consistência, com teste cada uma:

- Capacidades repetidas dentro de um mesmo módulo são rejeitadas (identificador duplicado).
- Toda capacidade em `provides` precisa ter o `module_id` do módulo que a declara.
- Nada de segredos, entrypoints ou caminhos de código nos descritores (CONSOL 5.2).
- O descritor guarda o `input_schema` como dado. A validação de uma entrada contra ele é do Gateway de Invocação (Etapa 10), não desta etapa.

### 2.3. Capacidade, ferramenta e serviço interno (passo 4)

- `kind` assume `tool` (capacidade que pode ser exposta ao modelo) ou `service` (uso interno entre módulos).
- `expose_to_agent = True` só é aceito quando `kind = tool`. Um `service` nunca é exposto.
- `side_effect` assume `read_only` ou `write` (decidido). Novos valores entram por ADR.
- `permission` é obrigatória e `scope` é a lista das chaves de escopo exigidas na autorização, por exemplo `collection` (decidido). O descritor **não** carrega valores de tenant, identidade ou permissões: esses vêm do contexto autenticado, na Etapa 02 (CONSOL 5.3).

### 2.4. Interfaces (`Protocol`) (passo 2)

Só as assinaturas, sem implementação. O Core as implementará nas etapas seguintes.

| Interface | Operações | Quem implementa depois |
|---|---|---|
| `ModuleLifecycle` | `initialize(config)`, `health()`, `shutdown()`, `describe_capabilities()` | Módulos; o Core a gerencia (Etapa 08) |
| `PluginRegistry` | `register_module(descriptor)`, `register_capability(descriptor, handler)` | Core (Etapas 04 e 05) |
| `InvocationHandler` | `invoke(request) -> InvocationResponse` | Módulos; o Gateway a chama (Etapa 10) |
| `Policy` | `authorize(capability, request) -> PolicyDecision` | Core (Etapa 09) |

Tipos de apoio: `HealthReport` (estado `healthy`, `degraded` ou `unavailable`, decidido, mais detalhe curto) e `PolicyDecision` (`allow` ou `deny`, com código e motivo sanitizado).

A porta de telemetria e o contexto de execução **não** entram agora (Etapa 02). Quando entrarem, `InvocationHandler.invoke` e `Policy.authorize` ganham o parâmetro de contexto. Isso é uma mudança de assinatura aceita, porque o SDK está em 0.1.0.

### 2.5. Envelope de invocação (passo 3)

Segue a seção 5.4 do CONSOL.

- **`InvocationRequest`:** `run_id`, `invocation_id`, `tool_call_id` (opcional), `capability_id`, `contract_version`, `deadline` (data e hora com fuso, opcional), `idempotency_key` (opcional), `trace_context` (mapa de texto, opcional) e `input` (mapa JSON).
- **`InvocationResponse`:** `status` (`ok` ou `error`), `output`, `error`, `duration_ms` e `artifact_refs` (referências a resultados grandes).
- Invariantes: `ok` exige `output` e proíbe `error`; `error` exige `error` e proíbe `output`.
- Identidade, tenant e permissões **não** fazem parte do envelope. Chegam por canal confiável (CONSOL 5.4).

### 2.6. Erros estruturados (passo 3)

- **`ErrorCode`**, com valores estáveis e textuais, exatamente os nove da seção 5.4: `INVALID_INPUT`, `CAPABILITY_NOT_FOUND`, `UNAVAILABLE`, `PERMISSION_DENIED`, `VERSION_MISMATCH`, `DEADLINE_EXCEEDED`, `BUDGET_EXCEEDED`, `CONFLICT`, `INTERNAL_ERROR`.
- **`StructuredError`** (valor imutável): `code`, `message` sanitizada, `retryable` e `details` limitados e serializáveis em JSON.
- **Exceções tipadas (decidido, ADR 0005):** `HarnessError` é a exceção base, e cada código tem uma subclasse que o fixa. Os módulos levantam essas exceções (ou exceções comuns), e o Gateway identifica a natureza do erro pela classe, sem interpretar texto.

| Exceção | `ErrorCode` |
|---|---|
| `InvalidInputError` | `INVALID_INPUT` |
| `CapabilityNotFoundError` | `CAPABILITY_NOT_FOUND` |
| `UnavailableError` | `UNAVAILABLE` |
| `PermissionDeniedError` | `PERMISSION_DENIED` |
| `VersionMismatchError` | `VERSION_MISMATCH` |
| `DeadlineExceededError` | `DEADLINE_EXCEEDED` |
| `BudgetExceededError` | `BUDGET_EXCEEDED` |
| `ConflictError` | `CONFLICT` |
| `InternalError` | `INTERNAL_ERROR` |

  - `HarnessError` tem o atributo `code` (fixado pela classe) e `diagnostic`, um texto opcional para a observabilidade. O `diagnostic` não é validado contra os limites, nunca é repassado ao modelo e não é o `message` do `StructuredError`. Assim, construir uma exceção nunca falha nem mascara o erro que o módulo queria sinalizar.
  - As exceções **não** têm `retryable`: quem o define é o Gateway, pela tabela do ADR 0005.
  - O `StructuredError` final é construído só pelo Gateway (Etapa 10). Dentro do SDK, as validações dos descritores e do envelope levantam `InvalidInputError` com mensagem fixa e curta, que não repete o valor recusado.
- **Limites (decididos):**

| Campo | Limite |
|---|---|
| `message` | 2.048 caracteres |
| `details` | 20 entradas, com valores simples (texto, número, booleano) |
| Chave de `details` | 64 caracteres |
| Valor textual de `details` | 1.024 caracteres |
| Erro inteiro | 16 KiB, medido sobre o JSON serializado em UTF-8 |

- **Limite excedido (decidido):** o SDK **rejeita** o valor com `INVALID_INPUT` e **nunca trunca em silêncio**. O truncamento explícito, com indicação de que houve corte, é responsabilidade da camada de tratamento de erros, fora do SDK, que o faz antes de construir o erro. Divisão de responsabilidades:

| Componente | Comportamento |
|---|---|
| SDK | Rejeita valores que excedam os limites |
| Tratamento de erros (etapas posteriores) | Sanitiza e trunca de forma explícita quando necessário |
| Observabilidade | Preserva o diagnóstico técnico relevante e sanitizado |

  Exemplo: um módulo gera uma mensagem de 3.000 caracteres. A camada de tratamento registra o diagnóstico sanitizado na observabilidade, reduz a mensagem com indicação de truncamento, o construtor do SDK valida a mensagem já dentro do limite e o erro estruturado segue para o Core.
- **Falha ao construir um erro (decidido):** a rejeição não pode mascarar o erro original nem gerar exceções recursivas. O erro de rejeição usa uma mensagem fixa e curta, que não repete o valor recusado, e é criado por um caminho que não revalida os próprios limites.
- **Diagnóstico técnico fora do erro (decidido):** stack trace, exceção original e detalhes internos não entram no `StructuredError` nem no `HarnessError`. Ficam para a camada de observabilidade: a porta de telemetria com implementação `NoOp` chega na Etapa 02, e o módulo Observability, que registra o diagnóstico, na Etapa 21. Esta etapa não define nenhum campo de diagnóstico.

### 2.7. Imutabilidade e serialização (passo 4)

- Valores imutáveis em todo o pacote: atributos não podem ser reatribuídos e coleções são tuplas ou mapas somente leitura.
- Cada DTO tem conversão para estrutura JSON e reconstrução a partir dela, com ida e volta sem perda. Enumerações serializam pelo valor textual.
- Campos desconhecidos na reconstrução são rejeitados, para não aceitar silenciosamente contratos de versões diferentes.

### 2.8. Sem frameworks de IA (passo 5)

O SDK não importa nenhum framework de IA nem de agentes. O teste de arquitetura já restringe o SDK à biblioteca padrão. Esta etapa acrescenta um teste que falha com mensagem explícita se aparecer um nome de uma lista de frameworks proibidos (por exemplo `langchain`, `litellm`, `openai`, `anthropic`).

## 3. Arquivos e áreas afetadas

Conforme o CONSOL: `sdk/src/harness_sdk/contracts/`, `models/`, `errors.py` e `sdk/tests/`. Proposta de layout:

```text
sdk/src/harness_sdk/
├── __init__.py            # exportações públicas deliberadas, sem I/O no import
├── errors.py              # ErrorCode, StructuredError, HarnessError e as nove exceções tipadas
├── models/
│   ├── __init__.py
│   ├── identifiers.py     # ModuleId, CapabilityId, ContractId, PermissionId
│   ├── versions.py        # Version, VersionConstraint
│   ├── descriptors.py     # ModuleDescriptor, CapabilityDescriptor, DependencyRequirement, enums
│   └── envelope.py        # InvocationRequest, InvocationResponse
└── contracts/
    ├── __init__.py
    ├── lifecycle.py       # ModuleLifecycle, HealthReport
    ├── registry.py        # PluginRegistry
    ├── invocation.py      # InvocationHandler
    └── policy.py          # Policy, PolicyDecision
sdk/tests/                 # um arquivo de teste por módulo acima
tests/architecture/        # teste de frameworks proibidos e de "sem cópias no Core"
docs/adr/0004-...md        # decisões de contratos (seção 5)
docs/implementation/01-contratos-fundamentais-sdk.md
```

Todo subpacote precisa de `__init__.py`; sem ele o teste de wheel falha, porque o arquivo ficaria fora do empacotamento.

## 4. Testes obrigatórios

Todos dublados, sem rede. Cobertura mínima de 90% sobre `harness_sdk` (política do ADR 0003).

| Exigência do CONSOL | Testes |
|---|---|
| Construção válida e inválida | Cada descritor e cada envelope com entradas válidas, campos ausentes, tipos errados, limites de tamanho e as regras de consistência da seção 2.2 |
| Serialização | Ida e volta em JSON de todos os DTOs; rejeição de campos desconhecidos; resultado compatível com `json.dumps` |
| Identificadores duplicados e inválidos | Formatos da seção 2.1, capacidades repetidas em um módulo, `module_id` divergente |
| Erros com códigos estáveis | Teste de "snapshot": os nove valores textuais de `ErrorCode` não mudam; `HarnessError` não expõe stack trace; cada exceção tipada carrega o código certo e é construída sem falhar |
| Limites dos erros | Cada limite da seção 2.6 no valor exato (aceita) e acima dele (rejeita com `INVALID_INPUT`): `message`, entradas, chave, valor textual e tamanho total de 16 KiB; nenhum truncamento silencioso |
| Exceções tipadas | Cada subclasse fixa o `ErrorCode` da tabela da seção 2.6; `diagnostic` longo e vazio não falham; não existe `retryable` nas exceções; erros de validação do SDK levantam `InvalidInputError` sem repetir o valor recusado |
| Falha ao construir um erro | A rejeição de um erro grande devolve `INVALID_INPUT` com mensagem fixa e curta, sem repetir o valor recusado, e sem exceção recursiva |
| Ausência de imports de frameworks | Teste de AST com a lista de proibidos, mais o teste de arquitetura existente |
| Imutabilidade | Reatribuir atributo falha; coleções internas não podem ser alteradas |
| Sem cópias no Core | Teste de arquitetura: nenhuma classe do Core com os nomes dos DTOs do SDK |
| Empacotamento | O teste de wheel existente cobre os arquivos novos do `src/` |

Fica também o gate de encerramento da seção 2.4 do CONSOL: Ruff, formatação, mypy estrito e a suíte inteira passando.

## 5. Decisões confirmadas

Confirmadas pelo dono do repositório em 15/12/2026.

| Decisão | Definição |
|---|---|
| Estrutura de dados | `dataclass(frozen=True)` |
| Interfaces | `Protocol` |
| Dependências externas no SDK | Nenhuma (o teste de arquitetura continua restringindo o SDK à biblioteca padrão) |
| `side_effect` | `read_only`, `write` |
| `HealthReport` | `healthy`, `degraded`, `unavailable` |
| `scope` | Lista de chaves exigidas na autorização |
| Limite de `details` | 20 entradas |
| Limite de `message` | 2.048 caracteres |
| Limite de chave em `details` | 64 caracteres |
| Limite de valor textual em `details` | 1.024 caracteres |
| Limite total do erro | 16 KiB |
| Diagnóstico técnico | Camada de observabilidade, depois dos contratos (Etapas 02 e 21) |
| Limite excedido | Rejeitar com `INVALID_INPUT`; truncamento silencioso proibido no SDK; truncamento explícito permitido fora do SDK |
| Falha ao construir um erro | Não mascara o erro original nem gera exceções recursivas |
| Exceções tipadas | Nove subclasses de `HarnessError`, uma por `ErrorCode`, com `diagnostic` opcional e sem `retryable` (ADR 0005) |
| Documentação | ADR 0004 |

Consequências: sem Pydantic, a validação e a conversão para JSON são escritas à mão no construtor e em métodos próprios de cada DTO, e o `uv.lock` não muda.

O ADR 0004 registra todas essas decisões, inclusive a de rejeitar valores acima do limite.

## 6. O que fica fora da Etapa 01

- Contexto de execução, deadline verificado, cancelamento, relógio injetável e porta de telemetria: **Etapa 02**.
- Schema e carregador de manifestos TOML, `HarnessSpec` e lock de composição: **Etapa 03**.
- Descoberta, registro de plugins e de capacidades: **Etapas 04 e 05**.
- Resolução de dependências e ordem de inicialização: **Etapa 06**.
- Gateway de invocação, validação de entrada contra JSON Schema e limites de tamanho: **Etapa 10**.
- Política de verdade, com negação por padrão: **Etapa 09**.
- Mapeamento reversível de identificadores para nomes de ferramentas de LLM: **Etapas 16 e 17**.
- Tratamento de erros com sanitização e truncamento explícito: **Etapa 10**, no Gateway de Invocação (ADR 0005).
- Registro de diagnóstico técnico de erros (stack trace, exceção original): módulo Observability, **Etapa 21**, via a porta de telemetria da Etapa 02.
- Qualquer módulo funcional, provider, CLI ou mudança no Core além da conferência de que ele não copia os DTOs.
- Mudanças no CI: os sinalizadores de `ci/features.json` continuam como estão.

## 7. Ordem de execução proposta

1. Escrever o ADR 0004 com as decisões da seção 5.
2. Testes e código de `errors.py`.
3. Identificadores e versões.
4. Descritores e enumerações.
5. Envelope de invocação.
6. Interfaces em `contracts/`.
7. API pública em `__init__.py`.
8. Testes de arquitetura (frameworks proibidos e ausência de cópias no Core).
9. Gate: Ruff, formatação, mypy, actionlint, suíte e cobertura.
10. Registro em `docs/implementation/01-contratos-fundamentais-sdk.md`, README e uma nova entrada no diário de bordo (sem alterar as anteriores).

Cada passo começa pelo teste que falha e termina com o teste passando.

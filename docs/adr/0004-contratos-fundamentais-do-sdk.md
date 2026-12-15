# ADR 0004 — Contratos fundamentais do SDK

**Status:** aceito em 15/12/2026. Implementado na Etapa 01 (ver [o registro](../implementation/01-contratos-fundamentais-sdk.md)). Complementa os ADRs [0001](0001-empacotamento-python.md), [0002](0002-ambiente-uv-lock-e-tipagem.md) e [0003](0003-escopo-politicas-e-qualidade.md).

## Contexto

A Etapa 01 do roteiro cria os contratos públicos mínimos do `harness-sdk`: identificadores, versões, descritores, interfaces, envelope de invocação e erros estruturados. A seção 0 do documento mestre exige um ADR para mudanças que afetem contratos públicos. O documento mestre deixa em aberto como representar os valores (`Protocol`, dataclass ou Pydantic) e propõe, sem fixar, os valores de `side_effect`, o estado de saúde, o significado de `scope` e os limites dos erros. O plano detalhado está em [etapa-01-contratos-fundamentais-sdk.md](../../agent-docs/etapa-01-contratos-fundamentais-sdk.md).

## Decisões

### Representação e dependências

- Os valores são `dataclass(frozen=True)`, com validação no construtor e conversão para estrutura JSON, e reconstrução a partir dela, escritas à mão em cada DTO.
- As interfaces são `typing.Protocol`.
- O SDK **não tem dependências externas**. Não se usa Pydantic. O teste de arquitetura continua restringindo o SDK à biblioteca padrão, e o `uv.lock` não muda por causa desta etapa.
- Valores imutáveis em todo o pacote: coleções são tuplas ou mapas somente leitura.
- Na reconstrução a partir de JSON, campos desconhecidos são rejeitados.
- Enumerações serializam pelo valor textual.
- O SDK não importa frameworks de IA nem de agentes.

### Identificadores e versões

| Tipo | Formato |
|---|---|
| `ModuleId` | `[a-z][a-z0-9_]{1,63}` |
| `CapabilityId` e `PermissionId` | Dois ou mais segmentos `[a-z][a-z0-9_]*` separados por ponto, até 128 caracteres |
| `ContractId` | Nome com letras minúsculas, dígitos e hífen, seguido de `.v<major>` (por exemplo `retrieval.v1`, `document-ingestion.v1`) |
| `Version` | `MAJOR.MINOR.PATCH`, inteiros sem zero à esquerda, comparável e ordenável |
| `VersionConstraint` | Cláusulas separadas por vírgula com `>=`, `>`, `<=`, `<`, `==`; versão parcial vale como `.0` |

Um identificador inválido falha com `INVALID_INPUT`. A comparação de versões usa só a biblioteca padrão, sem pré-lançamento.

### Descritores

- `DependencyRequirement`, `CapabilityDescriptor` e `ModuleDescriptor`, com os campos do plano da Etapa 01.
- `kind` assume `tool` ou `service`. `expose_to_agent` só é aceito para `tool`.
- `side_effect` assume `read_only` ou `write`. Novos valores exigem ADR.
- `permission` é obrigatória. `scope` é a lista das chaves de escopo exigidas na autorização, sem valores. Identidade, tenant e permissões efetivas vêm do contexto autenticado (Etapa 02), nunca do descritor nem do modelo.
- Capacidades repetidas em um módulo são rejeitadas, e toda capacidade declarada precisa ter o `module_id` do módulo que a declara.
- O `input_schema` é guardado como dado. A validação de uma entrada contra ele pertence ao Gateway de Invocação (Etapa 10).

### Interfaces e envelope

- Interfaces: `ModuleLifecycle`, `PluginRegistry`, `InvocationHandler` e `Policy`. Só assinaturas, sem implementação. A porta de telemetria e o contexto de execução ficam para a Etapa 02, que acrescentará o parâmetro de contexto a `InvocationHandler.invoke` e `Policy.authorize` (mudança aceita enquanto o SDK está em 0.1.0).
- `HealthReport.status` assume `healthy`, `degraded` ou `unavailable`.
- `InvocationRequest` e `InvocationResponse` seguem a seção 5.4 do documento mestre. `ok` exige `output` e proíbe `error`, e `error` exige `error` e proíbe `output`. Identidade e tenant ficam fora do envelope.

### Erros estruturados

- `ErrorCode` tem os nove valores estáveis da seção 5.4: `INVALID_INPUT`, `CAPABILITY_NOT_FOUND`, `UNAVAILABLE`, `PERMISSION_DENIED`, `VERSION_MISMATCH`, `DEADLINE_EXCEEDED`, `BUDGET_EXCEEDED`, `CONFLICT` e `INTERNAL_ERROR`. Os valores textuais não mudam sem nova versão do contrato.
- `StructuredError` é o valor validado, com `code`, `message` sanitizada, `retryable` e `details`. É construído só pelo Gateway (ADR 0005).
- **Exceções tipadas:** `HarnessError` é a exceção base, com o atributo `code` e um `diagnostic` opcional, que não é validado contra os limites e nunca é repassado ao modelo. Há uma subclasse por código, que o fixa:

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

  Elas não têm `retryable`, que é decidido pelo Gateway. Construí-las nunca falha. Dentro do SDK, as validações levantam `InvalidInputError` com mensagem fixa e curta, sem repetir o valor recusado.
- Limites:

| Campo | Limite |
|---|---|
| `message` | 2.048 caracteres |
| `details` | 20 entradas, com valores simples (texto, número ou booleano) |
| Chave de `details` | 64 caracteres |
| Valor textual de `details` | 1.024 caracteres |
| Erro inteiro | 16 KiB, medido sobre o JSON serializado em UTF-8 |

- **Limite excedido:** o SDK rejeita o valor com `INVALID_INPUT`. É proibido truncar em silêncio dentro do SDK. O truncamento explícito, com indicação de corte, é permitido apenas fora do SDK, na camada de tratamento de erros.
- **Falha ao construir um erro:** a rejeição não pode mascarar o erro original nem provocar exceções recursivas. O erro de rejeição usa mensagem fixa e curta, que não repete o valor recusado, e é criado por um caminho que não revalida os próprios limites.
- **Diagnóstico técnico:** stack trace, exceção original e detalhes internos não fazem parte do `StructuredError`, e o `diagnostic` do `HarnessError` serve só à observabilidade. Ficam para a camada de observabilidade: a porta de telemetria com implementação `NoOp` na Etapa 02 e o módulo Observability na Etapa 21.

Divisão de responsabilidades:

| Componente | Comportamento |
|---|---|
| SDK | Rejeita valores que excedam os limites |
| Tratamento de erros | Sanitiza e trunca de forma explícita quando necessário |
| Observabilidade | Preserva o diagnóstico técnico relevante e sanitizado |

## Consequências

- O SDK continua sem dependências, simples, rigoroso e previsível. Em troca, a validação e a serialização são código próprio, com testes de construção, ida e volta em JSON, rejeição de campos desconhecidos e limites exatos.
- Os limites dos erros nunca perdem dado em silêncio: quem produz uma mensagem maior precisa tratá-la antes de entregá-la ao SDK.
- A camada de tratamento de erros (sanitização e truncamento explícito) fica no Gateway de Invocação, na Etapa 10, conforme o [ADR 0005](0005-tratamento-de-erros-no-gateway.md).
- Trocar para Pydantic no futuro exigiria declarar a dependência, fixar a versão no lock, incluí-la na lista de permissões do teste de arquitetura e registrar um novo ADR.
- Os contratos nascem na versão `v1`. Mudanças incompatíveis exigem nova versão principal, política de migração e testes (documento mestre, seção 5.1).

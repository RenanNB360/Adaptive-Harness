# ADR 0005 — Tratamento de erros no Gateway de Invocação

**Status:** aceito em 15/12/2026. Ainda não implementado: a implementação é a Etapa 10, com o contrato de telemetria da Etapa 02. Complementa o [ADR 0004](0004-contratos-fundamentais-do-sdk.md).

## Contexto

O ADR 0004 faz o SDK **rejeitar** erros que excedam os limites, sem nunca truncar em silêncio, e deixa o truncamento explícito para uma camada fora do SDK. O roteiro não tinha uma etapa para essa camada. Além disso, o texto de um erro chega ao modelo, então é também um canal de conteúdo não confiável (injeção de prompt) e de vazamento de segredos. Os módulos funcionais dependem só do SDK, nunca de internals do Core, e por isso não podem usar um truncador do Core. A Etapa 10 já inclui "traduzir erros de terceiros em erro estruturado".

## Decisões

### 1. Onde a camada mora

- A camada de tratamento de erros faz parte do **Gateway de Invocação (Etapa 10)**. Não há etapa nova.
- O SDK define as regras, os módulos executam as funcionalidades e o Gateway controla o tratamento dos erros.
- Fluxo: o módulo executa, ocorre uma exceção, o Gateway a captura, **classifica, sanitiza e limita** as informações, o SDK valida o `StructuredError` construído e o erro estruturado é devolvido.
- Módulos levantam exceções simples ou exceções **tipadas definidas pelo SDK** (derivadas de `HarnessError`). Com elas o Gateway identifica a natureza do erro sem interpretar texto. Só o Gateway constrói o `StructuredError` final.

### 2. Política de truncamento (no Gateway)

| Propriedade | Regra |
|---|---|
| Indicador de truncamento | `…[truncado]` |
| `message` | 2.048 caracteres, incluindo o indicador |
| `details` | 20 entradas, incluindo as entradas de indicador de truncamento, quando necessárias |
| Chave de `details` | 64 caracteres |
| Valor textual de `details` | 1.024 caracteres |
| Erro inteiro | 16 KiB do JSON serializado em UTF-8 |

- Com mais de 20 entradas, o Gateway **preserva as mais relevantes** e sinaliza a perda, em vez de descartar as últimas. Exemplo de `details` resultante:

```json
{
  "module": "vector_store",
  "reason": "Connection timeout",
  "timeout_ms": 5000,
  "truncated": true,
  "omitted_fields": 8
}
```

- As entradas `truncated` e `omitted_fields` contam dentro do limite de 20.
- Se o erro passar de 16 KiB, o Gateway reduz primeiro os detalhes menos relevantes até respeitar o limite, preservando sempre o código, a mensagem e o `retryable`.

### 3. Sanitização

- O Gateway usa **mensagens predefinidas por código de erro** e não repassa o texto original de exceções de terceiros, que pode conter credenciais, dados privados ou instruções dirigidas ao modelo.
- Mensagens iniciais:

| Código | Mensagem predefinida |
|---|---|
| `INTERNAL_ERROR` | Ocorreu um erro interno durante a execução. |
| `UNAVAILABLE` | O recurso solicitado está indisponível. |
| `PERMISSION_DENIED` | A operação não está autorizada. |
| `DEADLINE_EXCEEDED` | O prazo de execução foi ultrapassado. |

- A mesma proteção vale para `details`, que são construídos de forma controlada e não copiados da exceção original.
- O diagnóstico técnico é encaminhado à observabilidade **depois de sanitizado**.

### 4. Classificação e `retryable`

Uma tabela centralizada no Gateway define o código e o `retryable`:

| Erro identificado | `ErrorCode` | `retryable` |
|---|---|---|
| Entrada inválida | `INVALID_INPUT` | Não |
| Capacidade inexistente | `CAPABILITY_NOT_FOUND` | Não |
| Serviço temporariamente indisponível | `UNAVAILABLE` | Sim |
| Falta de permissão | `PERMISSION_DENIED` | Não |
| Versão incompatível | `VERSION_MISMATCH` | Não |
| Tempo esgotado | `DEADLINE_EXCEEDED` | Condicional |
| Orçamento excedido | `BUDGET_EXCEEDED` | Não |
| Conflito de operação | `CONFLICT` | Condicional |
| Exceção desconhecida | `INTERNAL_ERROR` | Não |

`retryable` indica que uma nova tentativa **pode** ser apropriada, não que será executada automaticamente. O Harness ainda considera idempotência, orçamento e prazo disponível. Nos casos "condicional", o Gateway decide pelo contexto da invocação e, **sem informação suficiente, assume `false`**.

### 5. Observabilidade temporária

O Gateway registra diagnósticos sanitizados com o `logging` da biblioteca padrão **já na Etapa 10**. A implementação `NoOp` da Etapa 02 descartaria os diagnósticos se fosse usada sozinha.

| Etapa | Implementação |
|---|---|
| 02 | Contrato de telemetria e implementação `NoOp` |
| 10 | Logging básico e sanitizado para tratamento de erros |
| 11 | Integração com eventos e instrumentação |
| 21 | Observabilidade completa |

### 6. Falha da própria camada

Se o tratamento de erros falhar, o Gateway devolve uma resposta mínima de emergência, **construída e validada previamente**, que não passa pelo caminho de sanitização nem de truncamento. Isso evita erros recursivos.

```json
{
  "code": "INTERNAL_ERROR",
  "message": "Falha interna durante o tratamento do erro.",
  "retryable": false,
  "details": {}
}
```

## Consolidação

| Decisão | Definição |
|---|---|
| Localização da camada | Gateway de Invocação, Etapa 10 |
| Comportamento do SDK | Rejeitar valores inválidos |
| Comportamento do Gateway | Sanitizar e truncar explicitamente |
| Indicador | `…[truncado]`, dentro do limite |
| Excesso de detalhes | Preservar os mais relevantes e sinalizar perdas |
| Sanitização | Mensagens predefinidas e detalhes controlados |
| Classificação dos erros | Tabela centralizada no Gateway |
| `retryable` | Definido pelo Gateway conforme o contexto |
| Observabilidade temporária | Logging padrão a partir da Etapa 10 |
| Falha do tratamento | `INTERNAL_ERROR` fixo |

## Pontos a detalhar na Etapa 10

Este ADR fixa as regras, mas deixa dois detalhes para a implementação, que devem ser registrados em `docs/implementation/10-*.md`:

- o critério de **relevância** dos campos de `details` (ordem de prioridade ao preservar ou descartar);
- as mensagens predefinidas dos cinco códigos que a tabela da decisão 3 não cobre (`INVALID_INPUT`, `CAPABILITY_NOT_FOUND`, `VERSION_MISMATCH`, `BUDGET_EXCEEDED`, `CONFLICT`);

## Consequências

- Nenhuma etapa nova no roteiro. A Etapa 10 ganha as responsabilidades acima, e o documento mestre registra isso.
- O SDK oferece as **nove exceções tipadas** derivadas de `HarnessError`, definidas na Etapa 01 e no [ADR 0004](0004-contratos-fundamentais-do-sdk.md). O Gateway classifica pela classe da exceção; exceções que não sejam do SDK viram `INTERNAL_ERROR`.
- Entre as Etapas 10 e 21 os diagnósticos ficam só em logs do `logging` padrão, sem eventos estruturados.
- Os módulos não precisam sanitizar nem truncar: o Gateway é a única fronteira que o faz. Outros caminhos que produzam erros para o modelo (por exemplo o Model Gateway ou o MCP Gateway) precisarão passar por essa mesma fronteira ou ter regra equivalente. Isso ainda precisa ser verificado quando essas etapas chegarem.

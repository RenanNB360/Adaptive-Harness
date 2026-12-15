# Harness Platform — Arquitetura e roteiro de implementação consolidados

**Versão:** 0.2.0 | **Status:** especificação de referência para implementação | **Idioma:** português (Brasil)

**Precedência:** este arquivo consolida e substitui, para o desenvolvimento futuro, as diretrizes de `HARNESS_ARCHITECTURE.markdown` e `HARNESS_IMPLEMENTATION_ROADMAP.markdown` (versões 0.1.0). Os originais podem ser mantidos como histórico, mas não devem orientar implementações conflitantes. Este documento não é código executável nem comprovação de infraestrutura funcionando.

> **Princípio central:** a CLI constrói e administra o harness; o Agent Loop utiliza o harness; o usuário define objetivos, e não sequências de ferramentas. Módulos são independentes tecnicamente, mas podem ser agrupados funcionalmente. O catálogo cresce continuamente.

## Resumo normativo das mudanças

| Decisão consolidada | Regra |
|---|---|
| Interface | CLI Python interativa; nenhum frontend web e nenhum agente de recomendação/composição. |
| Operação agentic | `harness start` inicializa os componentes e abre a sessão natural; não existem comandos públicos `chat`, `run` ou `ingest`. |
| Reconfiguração | `add`, `remove` e `configure` somente após parar o harness; preservar dados e validar alterações antes de ativar. |
| Núcleo e motor | Harness Core primeiro; Agent Execution segundo, com Model Gateway fake antes do real. |
| Conhecimento | Document Ingestion unifica extração, OCR, chunking, embeddings e coordenação da persistência; Vector Storage e Retrieval Engine permanecem módulos separados. |
| Bundle | Selecionar qualquer membro de `knowledge_management` inclui os três; remover um implica propor remover todos, após confirmação. Não criar ciclos no grafo técnico. |
| Embeddings | Biblioteca interna compartilhada; perfil compatível por coleção; um modelo multilíngue inicialmente, seleção de providers/modelos e roteamento por coleção em evolução. |
| Infraestrutura | Embedded, Docker Compose e cloud híbrida; APIs internas mantidas; sandbox isolado. |
| Qualidade | Python, Ruff, pytest, testes cumulativos por etapa; Git e backups fora deste roteiro. |

**Atualização de 15/12/2026 (ADR 0002 e 0003):** Python 3.12 fixo, sem suporte a múltiplas versões; ambiente com **uv** e `uv.lock` versionado e atualizado só manualmente; dependências de desenvolvimento com versões exatas; mypy estrito; cobertura mínima de 90% com testes 100% dublados, sem rede nem serviços externos; teste de wheel; `.github/` e `ci/` fazem parte da estrutura oficial; licença PolyForm Noncommercial 1.0.0; nenhuma contribuição externa é aceita. Onde o texto abaixo divergir, esta atualização e os ADRs prevalecem.

**Leitura:** Parte I define arquitetura e contratos; Parte II define as 48 etapas e critérios de implementação. Para iniciar o repositório, consulte primeiro a estrutura-alvo e a estrutura mínima da Parte II (seções 1.1 e 1.2). Não gerar todas as pastas antecipadamente. Em conflitos, os requisitos normativos desta versão prevalecem sobre exemplos antigos. Exemplos de comandos, APIs e manifestos são propostas, não interfaces já implementadas.

# Parte I — Arquitetura

## 0. Como interpretar este documento

- **DEVE / NÃO DEVE:** requisito arquitetural, salvo alteração formal da decisão.
- **RECOMENDA-SE:** padrão inicial proposto, passível de revisão fundamentada.
- **PODE:** alternativa, extensão futura ou possibilidade de implementação.
- **Exemplo:** ilustração de um contrato, fluxo ou configuração; não representa API pronta nem obrigação de implementar todas as opções imediatamente.
- **ADR (Architecture Decision Record):** registro de decisão arquitetural. Alterações que afetem contratos públicos, fronteiras de módulos, segurança ou deployment devem ser registradas em ADR.

A arquitetura deve ser implementada incrementalmente. Não se deve interpretar o catálogo ilustrativo deste documento como lista fechada de funcionalidades nem como backlog que precisa ser concluído antes da primeira entrega.

## 1. Visão, objetivos e limites do projeto

### 1.1. Visão do produto

O projeto será desenvolvido em um monorepo, contendo um núcleo de plataforma, um motor de execução de agentes, módulos funcionais independentes, SDKs, ferramentas de composição, interfaces de uso e definições de infraestrutura.

O usuário poderá executar a plataforma localmente ou em infraestrutura própria. Por meio de uma CLI Python, o usuário escolhe módulos, estratégias e providers a partir do catálogo descoberto. O Composer resolve dependências e bundles, valida e gera uma configuração reproduzível e artefatos de implantação sem chamar um LLM. Após `harness start`, o agente recebe objetivos em linguagem natural e executa capacidades autorizadas. O usuário pode parar, adicionar/remover módulos e reiniciar.

Exemplos de uso:

- Harness documental: processar documentos, indexar informações, recuperar conteúdo relevante e responder com referências às fontes.
- Harness de programação: acessar um workspace autorizado, analisar arquivos, propor e aplicar mudanças permitidas e executar validações em ambiente isolado.
- Harness de pesquisa: utilizar ferramentas externas, consultar fontes, armazenar conhecimento e produzir sínteses.
- Harness analítico: recuperar dados e executar análises em ambientes apropriados, quando autorizado.
- Harness especializado: combinar capacidades presentes e futuras, sem exigir a criação de uma plataforma completamente diferente.

O catálogo cresce em três dimensões: horizontalmente (novos módulos), verticalmente (novas estratégias e providers dentro de módulos existentes) e operacionalmente (novos destinos de deployment e modos de execução).

### 1.2. Objetivos de engenharia

1. Extensibilidade por design e descoberta dinâmica de capacidades.
2. Alta coesão interna e baixo acoplamento entre módulos funcionais.
3. Contratos versionados independentes de bibliotecas, fornecedores e transporte.
4. Agent Loop reutilizável, capaz de operar sobre diferentes composições.
5. Execução local ou distribuída com comportamento de negócio equivalente dentro dos contratos e dos limites de cada ambiente.
6. Segurança, observabilidade, controle de custos e confiabilidade desde as primeiras entregas.
7. Composição declarativa, validada por código determinístico e reproduzível.
8. Facilidade de desenvolvimento incremental, testes e substituição de tecnologias.
9. Extensão por plugins com SDK e política explícita de confiança. O repositório não aceita contribuições externas (ADR 0003); a extensão é feita por quem o clona.
10. Ausência de dependência obrigatória de um único LLM, framework de agentes, banco vetorial ou provedor de nuvem.

### 1.3. Não objetivos iniciais

- Não criar um microserviço para cada função, classe ou algoritmo.
- Não implementar todos os módulos, providers e destinos de nuvem antes de validar o núcleo.
- Não criar um barramento distribuído, marketplace, ontologia completa, hot reload ou sistema multiagente avançado como pré-requisito do MVP.
- Não transformar o LLM em responsável por garantir permissões, dependências, contratos ou provisionamento de infraestrutura.
- Não permitir instalação automática de código de terceiros, acesso irrestrito a recursos ou mudanças de infraestrutura apenas porque o modelo sugeriu uma operação.
- Não reimplementar bancos vetoriais, modelos, protocolos ou coletores de telemetria já disponíveis, quando um adapter for suficiente.
- Não pressupor que toda operação da plataforma precise passar por um agente ou chamar um modelo de linguagem.

## 2. Decisões arquiteturais fundamentais

| ID | Decisão | Aplicação |
|---|---|---|
| ADR-001 | Monorepo modular | Código, contratos, SDK, testes e infraestrutura versionados no mesmo repositório; módulos com fronteiras claras. |
| ADR-002 | Microkernel Architecture | Núcleo mínimo e estável, extensível por registro e descoberta de módulos. Não significa construir um kernel de sistema operacional. |
| ADR-003 | Hexagonal Architecture (Ports and Adapters) | Lógica funcional separada de transporte, frameworks e fornecedores. |
| ADR-004 | Contract-First Development | Contratos públicos e schemas precedem integrações e implementações concretas. |
| ADR-005 | Capability-Based Composition | A composição é baseada em capacidades requeridas e fornecidas, não em nomes fixos de bibliotecas. |
| ADR-006 | Component-Based Modularity | Módulos funcionais completos; algoritmos relacionados permanecem como estratégias internas. |
| ADR-007 | Hybrid Deployment | Módulos podem suportar execução embedded ou remote, quando fizer sentido; infraestrutura externa pode ser obrigatória para certos providers. |
| ADR-008 | Declarative Configuration | TOML para manifestos e configuração; schemas para validação; lockfile para resolução reproduzível. |
| ADR-009 | Deterministic Control, Agentic Execution | LLM propõe ações; políticas e runtime validam, executam e limitam. |
| ADR-010 | Observability by Design | Instrumentação distribuída, propagação de contexto e backend substituível. |
| ADR-011 | Security by Design | Controles básicos obrigatórios, menor privilégio, isolamento e autorização em fronteiras. |
| ADR-012 | Incremental Delivery | Validar uma fatia vertical mínima antes de ampliar funcionalidades e infraestrutura. |
| ADR-013 | CLI-only deterministic composition | Sem frontend e sem LLM de composição; seleção humana e schemas. |
| ADR-014 | Natural-language runtime | start abre sessão; tools de tarefa não viram comandos públicos. |
| ADR-015 | Stopped-only reconfiguration | add/remove/configure com diff, confirmação, rollback e preservação dos dados. |
| ADR-016 | Knowledge Functional Bundle | Seleção all_or_none sem dependências circulares. |
| ADR-017 | Document Ingestion | Pipeline completo dentro de um módulo; storage e retrieval separados. |
| ADR-018 | Shared Embedding Runtime | Perfil por coleção, biblioteca interna e roteamento compatível. |

Esses ADRs são identificadores propostos, a serem materializados no repositório. O princípio aberto/fechado (OCP), Dependency Inversion, Inversion of Control, Strategy Pattern, Adapter Pattern, Composition Root e Pipeline Architecture sustentam as decisões acima. Event-driven architecture é útil para notificações e workloads desacoplados, mas não é exigência de toda interação.

### 2.1. Granularidade: módulos funcionais, não ferramentas isoladas

A unidade de composição externa é o **Functional Module**. Um módulo entrega uma responsabilidade coerente e contém capacidades internas, estratégias e providers. Um plugin é o mecanismo de extensão/registro; uma tool é uma operação invocável; um serviço remoto é uma forma de implantação. Esses termos não são equivalentes.

Exemplo: `document_ingestion` reúne carregamento, classificação, extração, OCR, preparação de texto, chunking, enriquecimento de metadados, embeddings, validação e coordenação da persistência. O usuário seleciona o módulo e escolhe estratégias internas. Não precisa instalar um microserviço para cada etapa.

`vector_storage` permanece separado: sua responsabilidade é armazenamento, indexação e consulta por meio de adapters para Qdrant, Pinecone, Weaviate, PostgreSQL + pgvector ou outros providers.

Critérios para separar um módulo: responsabilidade e dados próprios, reuso em diferentes harnesses, mudanças independentes, frequência de chamadas, requisitos de isolamento e escala, custo operacional e possibilidade de definir um contrato útil. Operações que mudam juntas e entregam um resultado comum devem, em geral, permanecer juntas.

Uma feature pode produzir várias capacidades e depender de outras. Não se deve forçar todos os módulos a implementar a mesma função genérica de execução. Há contratos especializados para providers, tools, políticas, observers, middleware, executores, estratégias e serviços.

### 2.2. Hexagonal Architecture na prática

O domínio e os casos de uso definem regras e portas. Adapters de entrada expõem API, CLI ou registro como plugin; adapters de saída conectam bancos, SDKs, APIs e outros módulos. As dependências de código apontam para abstrações internas/contratos compartilhados, e não para implementações concretas de outras features.

```mermaid
flowchart LR
    IN[Plugin entrypoint / HTTP / CLI] --> APP[Casos de uso]
    APP --> DOMAIN[Regras e modelos do módulo]
    APP --> PORT[Portas de saída]
    PORT -.implementadas por.-> AD[Adapters]
    AD --> EXT[Providers / serviços externos]
```

Não é necessário criar camadas vazias para módulos triviais. Preservar a direção das dependências é mais importante do que replicar uma árvore de pastas artificial.

## 3. Visão geral da arquitetura

```mermaid
flowchart TB
    U[Usuário] --> UI[CLI Python]
    UI --> COM[Harness Composer - Control Plane]
    COM --> CAT[Catálogo de módulos e schemas]
    COM --> RES[Resolver e validador determinísticos]
    RES --> SPEC[Harness Spec + lockfile + plano de deployment]
    SPEC --> CORE[Harness Core]
    CORE --> LOOP[Agent Execution / Agent Loop]
    CORE --> REG[Capability Registry e políticas]
    LOOP --> REG
    LOOP --> GW[Model Gateway]
    LOOP --> DIS[Tool Dispatcher]
    DIS --> MOD[Functional Modules / adapters]
    MOD --> EXT[Serviços remotos, MCP e infraestrutura]
    CORE -.telemetria.-> OT[Observability / OTel]
    LOOP -.telemetria.-> OT
    MOD -.telemetria.-> OT
```

### 3.1. Control Plane e Data Plane

| Plano | Responsabilidades |
|---|---|
| Control Plane | Interface, catálogo, descoberta de módulos instaláveis, seleção manual de módulos e bundles, resolução de dependências, configuração, validação, geração de artefatos, revisão de mudanças e deployment autorizado. |
| Data Plane | Execução real: Core, Agent Loop, Model Gateway, ferramentas, pipelines, memória, segurança, observabilidade, serviços e armazenamento. |

O Control Plane pode rodar no mesmo processo da CLI, mas tem fronteira lógica própria e não depende de um modelo. O runtime consome uma especificação validada, não texto livre. A CLI pode conectar-se a um runtime local ou remoto autenticado; não é necessário frontend nem API pública de composição. APIs internas de serviços e sessão remota são permitidas.

### 3.2. Quatro pilares

1. **Harness CLI / Composer:** seleção humana, configuração, planejamento, lifecycle e sessão no terminal.
2. **Harness Core:** registro, contratos, composição em runtime, políticas mínimas e extensibilidade.
3. **Agent Execution:** módulo prioritário após o Core; coordena decisões e ferramentas registradas.
4. **Functional Modules:** componentes de alto nível, extensíveis e com estratégias internas.

O Agent Loop é central à interação, mas os casos de uso internos são determinísticos e testáveis sem LLM. A ingestão é chamada pelo agente como operação única; testes e integrações internas podem invocá-la por contrato. Não oferecer um comando público específico de ingestão.

## 4. Harness Core — núcleo da plataforma

### 4.1. Responsabilidades obrigatórias

| Componente | Responsabilidade |
|---|---|
| Plugin Discovery | Descobrir manifestos, pacotes instalados e descritores de serviços explicitamente configurados. |
| Plugin Registry | Catalogar módulos, versões, estados, origem e entrypoints. |
| Capability Registry | Catalogar operações, contratos, providers, disponibilidade e visibilidade. |
| Contract Registry | Gerenciar identificadores e versões dos contratos e referências a schemas. |
| Dependency Resolver | Resolver dependências transitivas, restrições de versões, providers e conflitos; gerar plano ordenado. |
| Composition Root / DI | Instanciar implementações e injetar portas resolvidas; evitar imports de features concretas pelo Core. |
| Lifecycle Manager | Inicializar, verificar prontidão, parar e liberar recursos na ordem correta. |
| Invocation Gateway | Fronteira compartilhada de invocação e enforcement; resolve binding aprovado, aplica políticas, instrumenta e encaminha. |
| Policy Enforcement | Autorizar chamadas, validar escopo, identidade, tenant, permissões e limites mínimos; negar por padrão. |
| Configuration Manager | Carregar, validar e congelar a configuração efetiva de uma composição. |
| Event Bus / Hooks | Expor eventos e pontos de extensão definidos, sem dependência direta dos observadores. |
| Execution Context | Propagar IDs, identidade, deadline, cancelamento, orçamento e contexto de telemetria. |
| Health / Diagnostics | Diferenciar disponível, saudável, degradado, ausente e incompatível; fornecer diagnóstico sem expor segredos. |

O Core não deve implementar chunking, embeddings, busca vetorial, lógica de planejamento do agente ou roteamento específico de um fornecedor. Não deve conter uma enumeração rígida de todos os módulos possíveis.

A decisão de manter o Invocation Gateway no Core e um Tool Dispatcher no Agent Execution evita duplicação: o Dispatcher interpreta a chamada solicitada pelo modelo e a encaminha; o Gateway é a fronteira compartilhada para execução autorizada, também utilizada por workflows não agentic. Adapters de transporte podem viver no SDK ou no módulo consumidor, conforme a direção das dependências.

### 4.2. Descoberta e registro

Distinguir quatro conjuntos: módulos existentes no catálogo, módulos instalados/configurados, módulos inicializados e saudáveis, capacidades autorizadas para determinada execução. Um item presente no GitHub não está automaticamente disponível em runtime.

Fluxo de startup:

1. Ler a especificação e o lockfile; validar schema e origem.
2. Descobrir metadados sem executar código não confiável.
3. Validar versão do SDK, contratos, dependências, permissões e configuração.
4. Resolver providers e bindings; detectar ciclos e conflitos antes de inicializar.
5. Inicializar módulos autorizados em ordem topológica de dependências obrigatórias.
6. Registrar capacidades somente após validação e prontidão; verificar saúde de serviços remotos.
7. Publicar um snapshot versionado do registry para novas execuções.
8. Encerrar em ordem inversa, com drenagem de requisições e liberação de recursos.

Em Python, entry points declarados no `pyproject.toml` e descobertos por `importlib.metadata` são uma opção padronizada. O catálogo estático de manifestos continua necessário para o Composer conhecer módulos ainda não instalados. Ler metadados não equivale a carregar o entrypoint. Serviços remotos devem ser registrados com endereço, identidade e versão configurados, não por varredura indiscriminada de rede.

Estados sugeridos: `discovered`, `validated`, `initialized`, `ready`, `degraded`, `failed`, `stopping`, `stopped`, `disabled`. Se um módulo requerido falhar, a composição não deve ser marcada como pronta. Módulos opcionais podem ser desabilitados com diagnóstico, respeitando as políticas do harness.

### 4.3. Dependências, compatibilidade e atualização

- Resolver por identificador de capacidade e contrato, faixa de versão, configuração e constraints de segurança/deployment.
- Diferenciar dependências obrigatórias, opcionais e conflitos. Uma dependência opcional ausente não pode gerar erro silencioso numa operação que a exige.
- Detectar ciclos no grafo de inicialização. O grafo de execução pode conter loops intencionais e deve ser limitado; não confundir os dois grafos.
- Quando vários providers atendem ao mesmo contrato, aplicar preferência explícita do usuário ou regra documentada; não escolher silenciosamente um provider incompatível.
- Gerar lockfile com versão exata, dependências resolvidas, identidade do provider, hashes/digests quando aplicável e versão do catálogo.
- Inicialmente, mudanças no catálogo exigem recomposição e reinicialização controlada. Hot reload e troca durante uma execução ficam para fase futura; não misturar snapshots incompatíveis.

### 4.4. Hooks, eventos e interceptação

Hooks síncronos para validação obrigatória e interceptação que precisa produzir resultado antes de prosseguir. Eventos para notificação, telemetria e extensões desacopladas. No MVP, event bus in-process é suficiente. Mensageria distribuída pode ser adicionada quando houver necessidade comprovada de durabilidade ou desacoplamento temporal.

Eventos conceituais: `run.started`, `iteration.started`, `model.requested`, `model.completed`, `tool.requested`, `tool.denied`, `tool.started`, `tool.completed`, `tool.failed`, `retrieval.completed`, `checkpoint.saved`, `run.completed`, `run.failed`, `run.cancelled`, `module.health_changed`.

Envelope de evento: `event_id`, `event_type`, `schema_version`, `occurred_at`, `run_id`, `correlation_id`, `source`, `payload` sanitizado. Em eventos distribuídos, considerar entrega ao menos uma vez, deduplicação, retries limitados e idempotência. Falha em um observer não deve alterar o resultado de negócio, exceto quando a política exige auditoria durável antes de permitir uma ação sensível.

## 5. Contratos, manifestos e SDK

### 5.1. Modelo de contratos

| Contrato | Exemplos de operações |
|---|---|
| ModuleLifecycle | `initialize`, `health`, `shutdown`, `describe_capabilities` |
| ModelGateway | `generate`, `stream`, `describe_models` |
| ToolInvocation | `invoke` com input/output validados e contexto de execução |
| DocumentIngestion | `ingest` com escopo de fonte, coleção e relatório de processamento |
| EmbeddingRuntime | `embed_documents`, `embed_query`, `describe_profile` (biblioteca interna) |
| VectorStorage | `upsert`, `search`, `delete`, `describe_index` |
| Retrieval | `search` com consulta textual, filtros autorizados e referências às fontes |
| Memory | `retrieve`, `store`, `delete` |
| ContextEngineering | `build_context`, `estimate_budget` |
| Sandbox | `execute`, `status`, `cancel` dentro de escopo autorizado |
| Policy | `authorize` e decisões estruturadas |
| Telemetry | spans, métricas e eventos por uma API de instrumentação estável |
| Execution / State | `run`, `resume`, `cancel`, `checkpoint` (conforme maturidade) |

Os nomes são propostas de fronteiras. Contratos Python podem usar `Protocol`/ABC, DTOs tipados e validação com Pydantic ou equivalente. Contratos serializados devem usar JSON Schema e, para HTTP, OpenAPI quando aplicável. Em gRPC, Protobuf. Não transportar objetos Python arbitrários por rede nem adotar serialização insegura. Separar contrato interno de schema de tool quando a ferramenta precisar de uma projeção mais simples.

Versionar o contrato independentemente da versão do módulo. Alterações incompatíveis exigem nova versão principal, política de migração e testes. Versões dos schemas e das mensagens também devem ser explícitas. Usar convenções consistentes para IDs (por exemplo, `knowledge.retrieve` e `retrieval.v1`).

### 5.2. Manifesto de módulo (exemplo TOML)

```toml
manifest_version = 1
[module]
id = "document_ingestion"
version = "0.2.0"
display_name = "Document Ingestion"
description = "Carrega, extrai, prepara, vetoriza e indexa documentos autorizados."
core_compatibility = ">=0.2,<0.3"
sdk_compatibility = ">=0.2,<0.3"
category = "knowledge"
[execution]
supported_modes = ["embedded", "remote"]
entrypoint = "harness_document_ingestion.entrypoints.plugin:register"
image = "harness-document-ingestion:0.2.0"
[configuration]
schema = "schemas/config.json"
[[provides]]
id = "documents.ingest"
contract = "document-ingestion.v1"
kind = "tool"
input_schema = "schemas/ingest-input.json"
output_schema = "schemas/ingest-output.json"
description = "Ingere documentos autorizados em uma coleção configurada."
expose_to_agent = true
side_effect = "write"
permission = "documents.ingest"
[[requires]]
capability = "vector.upsert"
contract = "vector-storage.v1"
version_constraint = ">=1,<2"
optional = false
[defaults]
chunking_strategy = "recursive"
```

O manifesto declara apenas dependências técnicas reais. O vínculo com Retrieval Engine decorre do bundle de composição (seção 8), não de uma aresta de inicialização. `embedding_runtime` é dependência Python de pacote, não plugin ou capability a instalar pelo usuário. A configuração do embedding é resolvida por perfil de coleção. O manifesto é descritivo; identidade, permissões e bindings devem ser verificados pelo Core. `remote` só pode ser anunciado quando implementado/testado. Outros manifestos podem declarar conflitos, versões, requisitos de recursos, schemas de configuração e modos suportados. Não incluir segredos nem entrypoints escolhidos pelo LLM.

### 5.3. Descritor de capacidade e tool schema

A capacidade é uma operação oferecida pelo módulo. Uma tool é uma capacidade autorizada e exposta ao modelo. Nem toda capacidade precisa ser exposta.

```json
{
  "id": "knowledge.retrieve",
  "module_id": "retrieval_engine",
  "contract": "retrieval.v1",
  "description": "Pesquisa documentos autorizados por relevância e retorna trechos com referências.",
  "kind": "tool",
  "input_schema": {
    "type": "object",
    "properties": {
      "query": {"type": "string", "minLength": 1, "maxLength": 4000},
      "top_k": {"type": "integer", "minimum": 1, "maximum": 20}
    },
    "required": ["query"],
    "additionalProperties": false
  },
  "output_schema_ref": "schemas/retrieval-output.json",
  "side_effect": "read_only",
  "permission": "knowledge.read",
  "expose_to_agent": true,
  "timeout_ms": 5000
}
```

Nomes e limites são exemplos, ajustáveis por configuração. O schema público não recebe `tenant_id`, identidade ou permissões do modelo; tais valores são preenchidos pelo runtime autenticado. Mapear IDs internos para nomes aceitos por cada API de LLM, mantendo correspondência reversível, sem permitir colisões.

Cada binding em runtime associa o descritor a uma implementação autorizada (handler local, adapter remoto ou conexão MCP). Descrições e resultados externos são dados não confiáveis. O modelo não pode criar um binding válido apenas emitindo um nome inventado.

### 5.4. Envelope de invocação e erros

Campos de controle sugeridos: `run_id`, `invocation_id`, `tool_call_id`, `capability_id`, `contract_version`, `deadline`, `idempotency_key` quando aplicável, `trace_context` e `input`. Identidade e escopo são fornecidos por canal confiável e verificados na fronteira; não confiar em IDs de tenant enviados arbitrariamente pelo cliente.

Resposta: `status`, `output` validado ou `error`, `duration_ms` e referências a artefatos/resultados grandes. Erros estruturados incluem `code`, mensagem sanitizada, `retryable`, e metadados limitados. Códigos iniciais: `INVALID_INPUT`, `CAPABILITY_NOT_FOUND`, `UNAVAILABLE`, `PERMISSION_DENIED`, `VERSION_MISMATCH`, `DEADLINE_EXCEEDED`, `BUDGET_EXCEEDED`, `CONFLICT`, `INTERNAL_ERROR`. Não devolver stack traces ou segredos ao modelo.

### 5.5. Plugin SDK e testes de conformidade

O SDK deve oferecer interfaces, DTOs, registro de módulo/capacidade, helpers de configuração, contexto de execução, instrumentação, autenticação/interceptors e harness de testes de contrato. Não deve exigir import da implementação do Core por cada feature. Usar versões compatíveis do SDK e documentação para criação de módulos. O kit de testes verifica lifecycle, schemas, erros, concorrência quando suportada, autorização e equivalência de comportamento entre adapters.

## 6. Agent Execution — módulo prioritário após o Core

### 6.1. Responsabilidade

O Agent Loop é o motor de execução: recebe um objetivo, consulta as capacidades registradas, prepara contexto, solicita inferência ao Model Gateway, interpreta a próxima ação, executa operações autorizadas, incorpora resultados e encerra com resposta ou estado explícito. Não deve conhecer Qdrant, Pinecone, LiteLLM, Redis ou endpoints específicos. Deve ser uma funcionalidade de alto nível substituível, fora do Core.

Componentes internos: `loop`, `strategies`, `planning`, `action_selection`, `capability_discovery`, `capability_selector`, `tool_schema_builder`, `tool_dispatcher`, `state_management`, `result_processing`, `execution_budget`, `termination`, `checkpoint_integration`, `session_management` e `hooks`.

Estratégia inicial recomendada: loop sequencial, limitado e orientado a tool calling. ReAct, Plan-and-Execute, Reflection, workflows determinísticos, multiagente e outras estratégias podem ser acrescentadas dentro da mesma feature. Reflection deve ser opcional e limitada, não uma nova chamada ao LLM obrigatória em cada etapa. A implementação do runtime não deve depender de um framework específico; framework futuro é adapter/implementação.

### 6.2. Fluxo de execução

```mermaid
flowchart TD
    A[Receber solicitação e identidade] --> B[Inicializar estado e limites]
    B --> C[Descobrir capacidades saudáveis e autorizadas]
    C --> D[Selecionar ferramentas relevantes e preparar contexto]
    D --> E{Limites e cancelamento OK?}
    E -- Não --> X[Encerrar com motivo estruturado]
    E -- Sim --> F[Model Gateway: inferência]
    F --> G{Tipo de saída}
    G -- Resposta final --> H[Validar saída e concluir]
    G -- Tool call --> I[Validar schema, política e orçamento]
    I --> J{Autorizada?}
    J -- Não --> K[Registrar negativa e resultado controlado]
    J -- Sim --> L[Dispatcher / Core Invocation Gateway]
    L --> M[Processar resultado e checkpoint quando aplicável]
    K --> N[Atualizar estado]
    M --> N
    N --> C
    G -- Erro --> O[Recuperação limitada ou encerramento]
    O --> X
    O --> C
```

A cada iteração, verificar orçamento e deadline antes de novas chamadas; reservar recursos para o encerramento. Se houver múltiplas tool calls do modelo, a primeira versão pode processá-las em sequência, validando cada uma e mantendo as relações entre mensagens e `tool_call_id`. Paralelismo só deve ser introduzido quando houver dependências explícitas, segurança e testes.

Pseudocódigo de referência (não executável):

```text
run(request, context):
    state = initialize(request, context, registry_snapshot)
    while budget.can_continue() and not cancelled():
        eligible = registry.available_and_authorized(context, state.snapshot)
        selected = selector.select(eligible, state)
        model_input = context_builder.build(state, selected, budget)
        result = model_gateway.generate(model_input, deadline)
        state.record_model_result(result)
        if result.is_final:
            return finalize_validated(result, state)
        if result.is_error:
            if not recovery_policy.allows(result, budget): break
            continue
        for call in result.tool_calls:
            budget.check_and_reserve(call)
            outcome = dispatcher.invoke(call, state.allowed_tools, context)
            state.record_tool_result(call.id, outcome)
            checkpoint_if_configured(state)
    return finish_with_explicit_status(state)
```

O código determinístico gerencia autorizações, validação, execução e limites. O modelo pode escolher entre ações expostas, mas não pode alterar as políticas, executar código fora dos adapters ou expandir permissões. Não se deve depender de acesso a raciocínio privado do modelo: registrar ações, decisões estruturadas, tool calls e resultados necessários à operação.

### 6.3. Descoberta dinâmica e seleção de ferramentas

**Dynamic Capability Discovery** é requisito essencial. Quando um novo módulo compatível entra no catálogo instalado e é inicializado, seu manifesto e registro tornam suas operações descobríveis sem alterar o código do loop. O Agent Loop utiliza o snapshot vigente do registry e verifica disponibilidade/autorização antes da execução.

Pipeline de seleção: catálogo → módulos configurados → módulos saudáveis → capacidades permitidas para identidade/tenant → capacidades expostas como tools → relevância e orçamento de contexto → schemas compatíveis com o modelo.

Em catálogos pequenos, seleção por regras e descrições pode ser suficiente. Em catálogos grandes, introduzir Tool Retrieval (busca lexical/semântica, metadados, classificação de intenção e reranking). Reservar ferramenta de descoberta controlada ou reconsulta do catálogo para tarefas que exigem novas capacidades ao longo do loop. Filtro de relevância nunca substitui autorização. Medir tool selection accuracy, recall de seleção e custo.

Três classes de integração:

| Tipo | Exemplos | Controle |
|---|---|---|
| Tool Calling | Busca textual, leitura de arquivos, ferramentas MCP autorizadas | LLM propõe; runtime valida e executa |
| Runtime Services | Model Gateway, context builder, estado, checkpoints | Agent Loop / workflow determinístico |
| Cross-cutting | Segurança, auditoria, telemetria, quotas | Core e fronteiras dos módulos |

### 6.4. Tool Dispatcher e execução transparente

O Dispatcher recebe o nome e argumentos normalizados da chamada, correlaciona o `tool_call_id`, verifica se a ferramenta foi exposta naquela iteração e encaminha para o Invocation Gateway. O Gateway resolve um binding previamente validado e aplica políticas, deadline, instrumentação e contrato.

```mermaid
flowchart LR
    L[Agent Loop] --> D[Tool Dispatcher]
    D --> G[Core Invocation Gateway]
    G --> A[Local adapter]
    G --> B[Remote adapter HTTP/gRPC]
    G --> C[MCP adapter]
    A --> X[Handler in-process]
    B --> Y[Serviço independente]
    C --> Z[Servidor MCP autorizado]
```

Para o agente, a localização do provider é transparente no nível do contrato. O runtime ainda deve tratar falhas de rede, limites, latência e diferenças de consistência. Não permitir que o modelo escolha URLs, credenciais ou handlers arbitrários.

### 6.5. Estado, memória e condições de término

O estado da execução pertence ao Agent Execution: mensagens, iteração, plano opcional, tool calls, resultados, IDs, orçamento, configuração efetiva, referências e status. Memory Management é um módulo separado para informações reutilizáveis ao longo de sessões. Checkpoint durável serve à recuperação de execução, não substitui memória semântica.

Limites obrigatórios e configuráveis: `max_iterations`, `max_tool_calls`, `max_model_calls`, tokens de entrada/saída e total, deadline, custo estimado quando conhecido, tamanho dos resultados e chamadas repetidas. Timeouts individuais devem respeitar o tempo restante. Estados finais: `completed`, `failed`, `cancelled`, `budget_exhausted`, `needs_approval`, `capability_unavailable` ou equivalentes explícitos.

Não insistir indefinidamente em ferramentas ausentes, chamadas negadas ou argumentos repetidamente inválidos. A ausência de capacidade deve produzir diagnóstico ou resposta parcial, nunca alegação de que a operação foi executada. O agente pode solicitar aprovação quando prevista, mas não instalar módulos ou ampliar seus próprios poderes automaticamente.

## 7. Model Gateway — gerenciamento e roteamento de modelos

Módulo funcional que concentra integração com modelos, normalização de requests/responses, streaming, roteamento, fallback, rate limiting, controle de consumo e observabilidade. O Agent Loop não deve chamar SDKs de fornecedores diretamente.

RECOMENDA-SE avaliar LiteLLM como implementação inicial (SDK/Router no modo embedded ou Proxy no modo remote), mantendo contrato próprio para evitar lock-in. Providers possíveis: modelos em APIs, modelos open-source em runtime local ou servidores de inferência compatíveis. A lista de modelos, endpoints e aliases é configurável.

O catálogo de modelos deve descrever capacidades verificadas: tool calling, streaming, structured output, modalidades, janela de contexto efetiva, limite de saída, custo conhecido, localização de dados, permissões e disponibilidade. Não assumir que todos os modelos aceitam as mesmas ferramentas ou schemas. Validar compatibilidade antes de selecionar/fazer fallback.

Políticas internas: rota fixa, custo, latência, capacidade, disponibilidade ou estratégia customizada. Fallback não pode violar a política de dados nem enviar conteúdo a fornecedor não autorizado. Não repetir automaticamente uma chamada com efeitos externos; retries de inferência devem respeitar deadline e orçamento, evitando multiplicação de retries em camadas diferentes. Medir time-to-first-token quando houver streaming, duração, tokens, erros, rate limits, provider e custo estimado/real, quando disponível.

## 8. Conhecimento — bundle, ingestão, storage, retrieval e embeddings

### 8.1. Functional Bundle `knowledge_management` (requisito)

O catálogo apresenta Document Ingestion, Vector Storage e Retrieval Engine agrupados. Selecionar **qualquer um** inclui os três; a mesma regra vale para `init`, `add`, `configure` e leitura de configuração declarativa. `remove` de qualquer membro propõe remover todo o bundle e dependentes externos afetados, mostrando o diff antes da confirmação. Dados persistentes são preservados. O usuário pode trabalhar apenas com consulta em uma base já existente, mas os três módulos continuam presentes; isso não obriga a ingerir novamente ou dar permissão de escrita ao agente. Seleção de módulos não equivale à concessão de permissões.

```toml
[bundle]
id = "knowledge_management"
name = "Knowledge Management"
version = "1.0.0"
[composition]
selection_policy = "all_or_none"
members = ["document_ingestion", "retrieval_engine", "vector_storage"]
auto_include_members = true
preserve_data_on_removal = true
```

Este manifesto fica em `configs/bundles/knowledge_management.toml`. O catálogo e o Composer interpretam bundles genericamente, sem `if knowledge_management` na CLI/Core. O resolver expande primeiro seleções e agrupamentos até ponto fixo, depois resolve dependências reais por capacidades e versões. Detecta ciclos no grafo técnico; bundles sobrepostos precisam de regra de expansão e detecção de conflitos. O conjunto resolvido não deve perder a distinção entre seleção explícita e inclusão automática. A ordem técnica de inicialização decorre de contratos; por exemplo, o armazenamento pronto antes de ingestão/retrieval. Remover um módulo requerido fora do bundle também exige decisão explícita. O lock registra versões do bundle, membros, motivo de inclusão e bindings.

```mermaid
flowchart LR
    B[Bundle all_or_none] -.seleciona.-> I[Document Ingestion]
    B -.seleciona.-> R[Retrieval Engine]
    B -.seleciona.-> V[Vector Storage]
    I -->|upsert| V
    R -->|search| V
    I --> E[Shared Embedding Runtime]
    R --> E
```

As setas contínuas mostram dependências de serviço/biblioteca, as pontilhadas regras de composição. Não criar dependências recíprocas fictícias nem obrigar Retrieval Engine a importar Document Ingestion.

### 8.2. Document Ingestion — módulo funcional único

Unifica os antigos módulos Document Processing e Vector Processing. Um único módulo selecionável, com contrato de alto nível `documents.ingest`. O pipeline pertence a `features/document_ingestion`, não a um workflow externo duplicado. O agente seleciona a capacidade e fornece referências de fonte e coleção; a configuração determina estratégias, limites e comportamento. Não expor `chunk`, `embed` ou OCR como ferramentas separadas por padrão. Nenhum LLM é necessário para orquestrar as etapas internas. Algoritmos podem usar modelos de OCR/embedding conforme o provider selecionado.

```mermaid
flowchart TD
    A[Fonte autorizada] --> B[Loading e classificação]
    B --> C[Extração nativa / OCR por página]
    C --> D[Parsing de layout e normalização]
    D --> E[Chunking]
    E --> F[Metadados e proveniência]
    F --> G[Embedding Runtime: documentos]
    G --> H[Validação e deduplicação]
    H --> I[Vector Storage: upsert]
    I --> J[Relatório de ingestão]
```

**Responsabilidades internas:**

1. Loader: arquivos/diretórios autorizados; validar escopo, symlinks, tamanho, tipo real, limites de arquivos e formatos. Não seguir links externos ao workspace. Em modo remoto, receber referência a artefato acessível ao serviço, nunca presumir que um caminho local existe na nuvem.
2. Classificação por documento e página: texto nativo, digitalização, misto; escolher parser/OCR por configuração. Para PDF, avaliar PyMuPDF para texto nativo e OCR layout-aware para digitalizações. Preservar tabelas, títulos, cabeçalhos, rodapés, paginação, carimbos/assinaturas como evidências de layout quando suportado; não afirmar autenticidade de assinatura. Registrar qualidade e avisos. Começar com TXT e PDF simples, evoluir formatos conforme testes.
3. Extração e parsing: `ExtractedDocument` com `document_id`, `source_ref`, `content_version`, `content_hash`, seções, páginas, texto, offsets, metadados e `extraction_warnings`. Armazenar intermediários com política de retenção quando necessário para diagnóstico/retomada; não copiar arquivos inteiros ao prompt.
4. Preprocessing: normalização de encoding, limpeza conservadora, preservação do conteúdo relevante e estrutura. Não remover significado ou inventar texto ilegível.
5. Chunking: quatro estratégias configuráveis via Strategy Pattern: **recursive** (padrão inicial), **semantic**, **hierarchical** (parent/child e referências recuperáveis) e **fixed_size**. Configurar tamanho, overlap, separadores, limites de tokens e thresholds pertinentes; validar compatibilidade. Estratégias adicionais podem ser incorporadas. O corte semântico pode utilizar embeddings de segmentos conforme configuração, sem alterar o perfil de indexação inadvertidamente.
6. Metadata enrichment: origem, página, offsets, idioma, versão, categoria, IDs, relações pai/filho e atributos de acesso derivados de fonte confiável. Filtros de acesso são aplicados durante retrieval, não apenas gravados na ingestão. Conteúdo de documentos é dado não confiável e não altera políticas.
7. Embeddings: usar `EmbeddingRuntime.embed_documents` em lotes e perfil da coleção, validar dimensão, valores finitos, modelo/revisão, normalização e compatibilidade. Produzir `VectorRecord` com `record_id`, `document_id`, `chunk_id`, texto ou referência, vetor, perfil/versionamento, `source_ref`, metadados e versão do pipeline.
8. Deduplicação e persistência: IDs estáveis para documento/chunk/versão/perfil; upsert idempotente via porta `VectorStorage`, com autorização, batch, limites e erros estruturados. Não importar cliente concreto do banco. Nova versão ou troca de perfil/estratégia exige política explícita de reindexação; evitar registros obsoletos silenciosos.
9. Relatório: contagens de arquivos lidos, indexados, ignorados, falhos, chunks e registros confirmados, duração, avisos, referências de artefatos e status parcial. Não declarar sucesso antes de confirmação do storage. Batch, checkpoint, retries limitados e cancelamento não podem duplicar writes. Retomar somente unidades seguras, respeitando versão do pipeline.

Exemplo conceitual de entrada da tool: `source_ref`, `collection_id` (alias autorizado), modo de atualização permitido. Identidade, tenant e permissões vêm do runtime. Saída: `ingestion_id`, `status`, `processed`, `indexed`, `failed`, `skipped`, `errors`, `artifact_refs`. O workflow pode ser utilizado por código interno de testes sem LLM, mas a interação pública é natural pela sessão do `start`.

### 8.3. Vector Storage — módulo independente

Portas `upsert`, `search`, `delete`, `describe_index`, criação/validação de coleção e health. Adapters: Qdrant (candidato inicial), Pinecone, Weaviate, PostgreSQL + pgvector e outros. Não implementar todos antes de validar um. A API/adapter do módulo pode estar embedded mesmo com banco em outro processo ou gerenciado. Não confundir banco com seu adapter.

Declarar capacidades do provider: dense/sparse/hybrid, filtros, namespaces, batch, consistência, métricas e limites. Traduzir schema e filtros canônicos; nunca ignorar filtro de segurança não suportado. Erro claro quando incompatível. Persistir metadados do perfil e versão do índice. Trocar provider pode exigir migração explícita, e não deve apagar dados. `vector.search` é serviço interno por padrão; `knowledge.retrieve` é a ferramenta textual. Acesso vetorial bruto só pode ser exposto se houver necessidade, schema e política explícitos.

### 8.4. Retrieval Engine — módulo independente

Capacidade de alto nível `knowledge.retrieve`. Pipeline determinístico: consulta textual → seleção de coleção autorizada → resolução do perfil → `embed_query` → busca densa, esparsa ou híbrida → filtros aplicados no storage antes de expor resultados → fusão/reranking → deduplicação e seleção → trechos e citações. Pode usar BM25/sparse, RRF para fusão de rankings e cross-encoder para reranking, conforme disponibilidade; não chamar algoritmos equivalentes se provider não oferecer suporte. Recuperação hierárquica pode retornar pais dos chunks selecionados. Controlar top-k, limiar, tamanho, deadline e budget. Nunca buscar em outro tenant sem autorização.

O Agent Loop recebe evidências com IDs, origem, página e score (sem prometer comparabilidade entre providers). Resposta final em linguagem natural via Model Gateway; se evidências insuficientes, informar. Cache opcional inclui tenant, escopo de acesso, versão da coleção e perfil, parâmetros e TTL. Avaliar recall@k, MRR, nDCG, latência e faithfulness/answer correctness da resposta com golden dataset. O Retrieval Engine não executa extração/chunking de documentos novamente.

### 8.5. Shared Embedding Runtime — biblioteca Python interna

`packages/embedding_runtime/`: pacote instalável compartilhado, não aparece como plugin na CLI, não tem Dockerfile nem ciclo de vida de serviço próprios por padrão. Contém contratos `embed_documents`, `embed_query`, `describe_profile`, adapters/providers, batching, tratamento de erros, telemetria, validação e resolução de perfil. Ingestion e Retrieval importam o contrato/pacote compartilhado, não o código uma da outra. Quando remotos, cada container empacota a biblioteca compatível e recebe a mesma configuração de perfis/versão por coleção. Não presumir memória compartilhada entre processos. Model Gateway de LLMs e runtime de embeddings têm responsabilidades separadas.

Perfil canônico: `profile_id`, `provider`, `model`, `model_revision`, `dimensions`, `normalization`, `distance_metric`, `languages`, `document_instruction`, `query_instruction`, `collection_id` ou vínculo explícito a coleção, revisão do perfil e do índice. Resolver identidade e configuração do provider de modo seguro; segredos por referência. As instruções de consulta/documento podem diferir por design de modelos assimétricos, mas precisam ser compatíveis com o mesmo espaço. Igualdade de dimensão sozinha não demonstra compatibilidade. Guardar fingerprint dos atributos que definem o espaço de representação; comparação no início da ingestão e retrieval, com falha explícita se índice incompatível.

```toml
[embedding_profiles.general_multilingual]
provider = "local"
model = "configured-multilingual-model"
model_revision = "pinned-revision"
dimensions = 768
normalization = "l2"
distance_metric = "cosine"
languages = ["pt", "en"]
[collections.general]
embedding_profile = "general_multilingual"
```

Valores acima são fictícios e devem ser preenchidos pelo modelo/provider real. Não fixar dimensão ou instruções sem confirmação. Para V1, um modelo multilíngue compartilhado, selecionado e fixado após avaliação de qualidade em português e inglês, licença e recursos. V2: permitir escolha do provider/modelo na CLI (Sentence Transformers, Hugging Face, APIs compatíveis etc.). V3: vários perfis e roteamento determinístico por coleção/domínio. A consulta resolve o perfil da coleção, não troca arbitrariamente de modelo por custo, idioma ou fallback. Se roteamento por idioma selecionar outra coleção, a seleção deve ser autorizada e explícita; fan-out usa perfil de cada coleção e fusão de rankings compatível, não compara scores brutos de espaços diferentes. Trocar o modelo exige nova coleção ou reindexação/migração controlada, nunca misturar espaços. Modelo indisponível resulta em erro ou fallback somente para implementação comprovadamente equivalente. Testar incompatibilidade de revisão com mesma dimensão, query/document encoding, idiomas, indisponibilidade, migração e isolamento.

### 8.6. Testes de composição do bundle

- Selecionar individualmente cada membro deve produzir o mesmo conjunto resolvido; repetição é idempotente.
- Remover um exige confirmar remoção do conjunto e de dependentes externos; rejeitar confirmação mantém spec e lock intactos.
- Nenhum ciclo técnico; inicialização de storage antes dos consumidores; biblioteca de embeddings não consta como plugin.
- Perfil inválido bloqueia consulta/ingestão; base existente só leitura pode consultar sem processar documentos; `documents.ingest` não é exposta nessa política.
- Mock LLM em sessão escolhe uma chamada de ingestão e depois uma de recuperação. Medir chamadas de alto nível, resultados reais dos adapters, erros parciais e proveniência. Não exigir chamadas individuais a OCR/chunk/embedding.

## 9. Context Engineering e Memory Management

### 9.1. Context Engineering

Módulo responsável por montar o contexto do LLM: mensagens prioritárias da plataforma, solicitação do usuário, estado, descrições de ferramentas, memória relevante e resultados de retrieval. Estratégias internas: seleção, compactação, sumarização, pruning, ranking e montagem de contexto. Respeitar a janela efetiva do modelo, reservar tokens para saída, não remover instruções de segurança ou informações necessárias à integridade de tool calls, preservar proveniência e demarcar conteúdo externo como dados. O contexto deve ser recomposto quando mudar o modelo ou orçamento.

### 9.2. Memory Management

Módulo de armazenamento e recuperação de informação entre sessões/execuções. Tipos possíveis: working memory (quando compartilhada), episódica, semântica e procedural. Providers: in-memory para teste, SQLite para uso local, Redis ou PostgreSQL quando apropriado, Vector Storage para busca semântica. Definir escopo por usuário/tenant, retenção, TTL, consentimento/configuração, correção, exclusão e proveniência. Não gravar toda interação automaticamente; aplicar critérios de relevância e política de dados. A memória nunca concede novas permissões nem é fonte de instruções superiores às políticas do runtime.

## 10. MCP Gateway — interoperabilidade externa

O Model Context Protocol (MCP) é uma integração externa padronizada, não o mecanismo obrigatório de comunicação entre todos os módulos. O harness atua como host que gerencia clients conectados a servidores MCP. Seu módulo MCP Gateway pode, opcionalmente, expor capacidades do harness como MCP Server para consumidores externos.

```mermaid
flowchart LR
    CORE[Core / Agent Execution] --> HOST[MCP Gateway: host e clients]
    HOST --> S1[Servidor MCP A]
    HOST --> S2[Servidor MCP B]
    EXT[Host externo] --> OWN[MCP Server opcional do harness]
    OWN --> CORE
```

Responsabilidades internas:

- Configurar endpoints/processos permitidos, versão de protocolo, transporte, credenciais e lifecycle de conexões.
- Descobrir tools, schemas e capacidades anunciadas; mapear ferramentas a IDs internos com namespace por servidor; distinguir tools, resources e prompts.
- Registrar descritores aprovados no Capability Registry; atualizar disponibilidade de acordo com conexão e mudanças do catálogo suportadas pela versão negociada.
- Converter chamadas e respostas MCP para DTOs do harness, validar argumentos/resultados, tamanho, timeout e cancelamento; manter isolamento entre conexões.
- Usar autenticação e autorização conforme transporte/servidor e versão do protocolo; tokens de audiência/escopo apropriados, sem repassar credenciais de forma indiscriminada.
- Permitir `stdio` para integrações locais confiáveis ou Streamable HTTP para integração remota quando suportados; conferir a versão de especificação e SDK adotada antes de codificar.
- Tratar descrições, prompts, resources e retornos de servidores como dados não confiáveis. Catálogo externo não pode alterar políticas. Aprovar novos servidores e ferramentas antes de expô-los.

Um servidor MCP não se torna seguro apenas por implementar o protocolo. Operações de escrita, acesso a dados sensíveis e ações externas exigem políticas do harness e do serviço de destino. Não expor todos os métodos internos via MCP Server por padrão. Não depender de suporte universal a propagação de trace no MCP; instrumentar o lado cliente e propagar contexto apenas onde houver suporte documentado.

## 11. Sandbox, workspace e operações sobre arquivos

### 11.1. Sandbox

Módulo funcional para execução controlada de tarefas que exigem um ambiente isolado. Deve permanecer separado do processo que coordena o agente quando executar código não confiável. A implementação pode usar um serviço de execução próprio, infraestrutura especializada ou outro provider de isolamento com garantias adequadas ao risco.

O contrato deve receber uma referência autorizada de workspace, tarefa, limites de recursos, deadline e política de execução. Deve retornar status, código de saída, stdout/stderr limitados e sanitizados, duração e referências a artefatos. O modelo não deve ter acesso direto ao plano de controle de containers, credenciais do host ou permissões administrativas.

Requisitos de isolamento:

- Menor privilégio, identidade de execução separada e ambiente descartável ou explicitamente gerenciado.
- Filesystem e workspace limitados, sem acesso por padrão a arquivos pessoais, segredos ou volumes do host não autorizados.
- Limites de CPU, memória, disco, processos, saída, duração e concorrência; encerramento e limpeza em caso de falha.
- Acesso à rede negado por padrão quando não necessário; destinos explicitamente autorizados quando houver dependência legítima.
- Nunca expor o socket do Docker ou credenciais de infraestrutura ao processo que executa código do agente. Não tratar um container padrão como fronteira suficiente para todo código adversarial; avaliar isolamento reforçado ou serviço especializado conforme ameaça.
- Registrar operações e resultados sem coletar desnecessariamente dados sensíveis. Revalidar autorização antes de cada execução e antes de promover artefatos ao workspace real.

O modo de deployment do Sandbox não precisa seguir o dos demais módulos. Um harness embedded pode utilizar um Sandbox remoto. A ausência de infraestrutura de isolamento apropriada deve desabilitar a execução de código não confiável, em vez de fazê-la no processo principal.

### 11.2. Workspace / File Management

Módulo funcional possível para operações de leitura e escrita de arquivos: `file.read`, `file.list`, `file.propose_patch`, `file.apply_patch`, `file.create`. Separar acesso e persistência de arquivos da execução de código. Quando a tarefa exigir edição, o agente pode usar o módulo de workspace e depois solicitar validação no Sandbox, desde que as capacidades estejam disponíveis e autorizadas.

Uma consulta ao banco vetorial recupera representações e trechos; não é, por si só, acesso de escrita ao documento original. Para editar um texto indexado, obter a referência de origem, acessar a versão autorizada no storage de documentos/workspace, verificar a versão, aplicar mudança sob política e reindexar quando necessário. Preservar trilha de auditoria, diff, possibilidade de recuperação e controle de conflitos. Mudanças destrutivas ou fora do escopo explicitamente concedido exigem aprovação conforme política.

## 12. Segurança — controles transversais e módulo extensível

Segurança não é uma funcionalidade que pode ser inteiramente desligada. O Core deve conter enforcement básico obrigatório; o módulo Security amplia políticas, integrações de identidade, guardrails e auditoria. Sem módulo avançado, continuar a aplicar validação de schemas, autorização mínima, isolamento, escopo e limites. Uma composição com dependências de segurança ausentes deve falhar de forma segura.

### 12.1. Fronteiras de confiança

Tratar usuário autenticado, interface, Composer, runtime, LLM, plugins, documentos, servidores MCP, providers, Sandbox e bancos como fronteiras distintas. Conteúdo produzido pelo modelo ou recuperado de fontes externas não é uma credencial nem uma instrução confiável de sistema. O backend controla identidade, escopo e destino das operações.

| Área | Diretriz |
|---|---|
| Identidade | Autenticação de usuários e serviços; identidades distintas quando distribuído; tokens de curta duração quando suportados. |
| Autorização | RBAC para papéis e ABAC para atributos, contexto, tenant e recursos; negar por padrão; aplicar no runtime e no serviço de destino. |
| Isolamento de dados | Namespace e controle de acesso por tenant/usuário; checar no armazenamento, cache, retrieval, memória e artefatos. |
| Segredos | Secret Manager/serviço equivalente na nuvem; mecanismo local adequado; nunca em manifesto, log, prompt, imagem ou commit. |
| Entrada e saída | Validação de schema, tipo, limites, origem e sanitização adequada ao consumidor; proteção contra conteúdo externo malicioso. |
| Ações com efeitos | Classificar leitura, escrita, exclusão, execução e ações externas; aprovação e idempotência conforme efeito. |
| Rede | TLS quando aplicável, rede privada ou autenticada, destinos permitidos e proteção contra solicitações a endpoints arbitrários. |
| Cadeia de suprimentos | Dependências fixadas, revisão de plugins, SBOM, scan de imagens, provenance/digest e atualização controlada. |
| Privacidade | Minimização, retenção, exclusão, consentimento/configuração e localização dos dados; observar obrigações legais aplicáveis. |

### 12.2. Política por capacidade

O descritor informa a permissão requerida e o efeito pretendido, mas o enforcement não deve confiar cegamente em declarações de plugins externos. Revisar origem, permissões e comportamento. A decisão de autorização deve considerar identidade autenticada, operação, recurso, escopo, atributos confiáveis, contexto da execução e política ativa. Verificar novamente no serviço remoto sempre que houver fronteira independente.

Exemplo de política declarativa conceitual:

```toml
[security]
default_decision = "deny"
allowed_capabilities = ["knowledge.retrieve", "file.read"]
require_approval_for = ["file.apply_patch", "external.write"]
allow_untrusted_embedded_plugins = false

[security.data]
allow_cross_tenant_access = false
telemetry_capture_content = false
```

A aprovação deve estar vinculada à operação, argumentos/recurso, identidade, versão e prazo, não a uma autorização genérica sem limites. Uma alteração na operação exige nova avaliação. O runtime deve conseguir explicar a negativa sem revelar dados protegidos.

### 12.3. Plugins confiáveis e de terceiros

Plugins embedded compartilham o processo e geralmente possuem os privilégios desse processo. Contratos, schemas e hooks **não** constituem sandbox. Inicialmente, carregar apenas código de origem aprovada e explicitamente instalado. Plugins externos ou não confiáveis devem ser avaliados e, quando permitido, executados fora do processo, com identidade e recursos limitados; um serviço remoto ainda exige autenticação e política. O catálogo pode conhecer um plugin sem ter permissão para instalá-lo ou executá-lo.

## 13. Observabilidade — instrumentação local, coleta independente

### 13.1. Decisão arquitetural

Utilizar OpenTelemetry (OTel) como padrão inicial de instrumentação e propagação de contexto. O módulo Observability gerencia configuração, processamento/exportação e integração com backends; a instrumentação deve existir nos pontos relevantes do Core, Agent Execution, adapters e serviços. Não é possível obter todos os eventos internos de uma aplicação arbitrária apenas instalando um coletor externo.

Camadas:

1. **Instrumentação:** API/SDK, hooks, decorators, middleware, interceptors e instrumentação automática quando compatível. Instrumentar operações de negócio relevantes manualmente quando necessário.
2. **Propagação:** contexto ativo no processo; W3C Trace Context (`traceparent`, `tracestate`) através de HTTP e carriers apropriados em outros transportes. Mensageria pode usar contexto e links conforme semântica. Não colocar segredos ou dados pessoais em baggage.
3. **Coleta e exportação:** OTel Collector opcional/independente via OTLP, processadores, sampling, redaction, batching e exporters.
4. **Backend:** Jaeger ou Grafana Tempo para traces, Prometheus para métricas, backend de logs estruturados e Langfuse ou equivalente para análise de aplicações LLM quando adequado. Verificar integrações e evitar duplicar instrumentação.

```mermaid
flowchart TB
    A[Core / Agent Loop - OTel API] --> O[OTel Collector]
    B[Document Ingestion / Retrieval - OTel SDK] --> O
    C[Model Gateway / MCP / Sandbox - Instrumentação] --> O
    O --> T[Traces]
    O --> M[Metrics]
    O --> L[Logs]
    T --> V[Dashboards e investigação]
    M --> V
    L --> V
```

A instrumentação pode existir mesmo sem backend configurado. Um provider NoOp é aceitável para telemetria opcional em desenvolvimento/uso local; trilha de auditoria obrigatória e controles de segurança não podem se tornar NoOp por consequência. Em produção, adotar perfil mínimo de observabilidade e alertas. Falhas no exportador não devem bloquear indiscriminadamente o fluxo; buffers precisam ser limitados e perdas observáveis.

### 13.2. Distributed tracing

Cada execução inicia um span raiz (ou continua o contexto válido da chamada recebida). Criar spans filhos por iteração, geração de modelo, retrieval, embedding, consulta vetorial, invocação de ferramenta, chamada MCP, ação de política, checkpoint e operação remota significativa. Não é necessário instrumentar cada linha do código.

Exemplo de árvore de spans:

```text
harness.run
├── agent.iteration [1]
│   ├── capability.select
│   ├── context.build
│   ├── model.generate
│   └── tool.invoke [knowledge.retrieve]
│       ├── policy.authorize
│       └── retrieval.search
│           ├── embedding.embed_query
│           ├── vector_storage.search
│           └── retrieval.rerank
└── agent.iteration [2]
    ├── context.build
    ├── model.generate
    └── run.finalize
```

Spans correlacionados compartilham Trace ID, mas possuem Span IDs próprios e relações de parentesco/links. `run_id` identifica a execução de negócio e permanece útil quando há checkpoints, retries ou múltiplos traces. `invocation_id` identifica uma tentativa/operação conforme contrato; `tool_call_id` correlaciona a mensagem do modelo e o retorno. Não confundir correlation ID com credencial.

### 13.3. Métricas, logs e SLOs

| Domínio | Indicadores recomendados |
|---|---|
| Runtime | taxa de execuções, duração p50/p95/p99, sucesso, falhas, cancelamentos, iterações, término por orçamento |
| Model Gateway | latência, time-to-first-token, tokens de entrada/saída, custo estimado, falhas, rate limits, fallbacks |
| Ferramentas | invocações, duração, erros por categoria, timeouts, negativas de política, chamadas repetidas |
| Retrieval | duração, número de consultas, top-k, taxa de resultados vazios, cache hit, qualidade offline |
| Ingestão | documentos/chunks processados, throughput, falhas parciais, backlog, tempo de indexação |
| Infraestrutura | CPU, memória, concorrência, fila, idade do item mais antigo, saturação, disponibilidade |
| Sandbox | execução concluída/falha, duração, término por limite, recursos agregados |

Logs estruturados em JSON com timestamp, severity, service/module, versão, event name, Trace ID/Span ID quando disponíveis, run ID e código de erro. Métricas devem evitar labels de alta cardinalidade como IDs únicos de usuário ou execução. Não registrar prompts completos, conteúdos de documentos, argumentos de ferramentas, tokens de autenticação, segredos ou raciocínio privado do modelo por padrão. Captura de conteúdo requer configuração explícita, finalidade, redaction, retenção e controle de acesso.

SLOs devem ser estabelecidos com medições de workload representativo. Não fixar promessas de latência e custo sem benchmark. Alertar por erro, saturação, backlog e violação de orçamento/SLO; investigar por trace, não apenas por volume de logs.

## 14. Confiabilidade, estado durável e controle de carga

O núcleo e o Agent Loop têm controles básicos de timeout, cancelamento e orçamento. Um módulo Reliability pode fornecer estratégias avançadas de retry, circuit breaker, checkpointing, durable execution e recuperação. Um módulo Infrastructure pode oferecer filas, worker pools, admission control e backpressure. O catálogo pode agrupar ou reorganizar esses módulos conforme as fronteiras se tornem claras.

### 14.1. Falhas e recuperação

- Propagar deadline fim a fim; cada camada respeita o orçamento restante.
- Retry somente para falhas transitórias e operações idempotentes ou comprovadamente seguras para repetição; utilizar backoff com jitter e teto. Respeitar `Retry-After` quando apropriado.
- Evitar retries multiplicativos entre gateway, SDK, HTTP client e Agent Loop. Definir dono da política para cada fronteira.
- Circuit breaker e bulkheads para reduzir falhas em cascata; fallback não deve alterar semântica, permissão ou residência de dados sem autorização.
- Idempotency key estável por operação lógica com efeito; vincular a identidade, recurso e payload conforme contrato. Registrar resultados quando houver possibilidade de repetição.
- Se uma escrita remota falhar após envio e seu efeito for incerto, consultar status/reconciliar antes de repetir. Não prometer exactly-once para operações externas arbitrárias.
- Cancelamento cooperativo, propagação para serviços e status explícito quando a operação já ocorreu.

### 14.2. Checkpoints e durable execution

Checkpoint deve representar uma fronteira consistente: estado serializável, versão de schema, snapshot/configuração, mensagens, resultado de chamadas, orçamento, step e referências de artefatos. Salvar antes de ações externas relevantes quando necessário e depois da confirmação de efeito. Retomar com contrato/configuração compatível e verificar idempotência; nunca executar novamente uma escrita apenas porque o processo reiniciou.

Persistência local pode iniciar em SQLite para um cenário simples; produção distribuída pode usar PostgreSQL ou storage apropriado. Redis pode servir a cache, locks ou estados temporários conforme configuração; durabilidade depende do desenho e configuração, não apenas do nome do banco. Aplicar controle de concorrência, lease/fencing ou versão otimista quando houver múltiplos workers.

### 14.3. Escalabilidade e backpressure

Primeira versão: execução sequencial dentro de cada run, sem exigir event bus distribuído. Isso não impede concorrência entre runs independentes quando houver necessidade e limites. Evoluir para worker pool, filas limitadas, admission control e backpressure antes de escalar indiscriminadamente.

Separar workloads interativos (inferência/resposta) de ingestão pesada e tarefas demoradas. Usar filas com capacidade explícita, quotas por tenant, prioridades justificadas, limites de concorrência, políticas de rejeição ou espera e métricas de idade da fila. Não permitir crescimento ilimitado de filas. Escalar módulos pesados independentemente quando os dados indicarem necessidade, por exemplo inferência, OCR, ingestão ou Sandbox.

## 15. Comunicação e infraestrutura híbrida

### 15.1. Modos de execução

| Modo | Característica | Uso típico |
|---|---|---|
| Embedded | Implementação carregada no mesmo processo; chamadas tipadas de função | Core, Agent Loop, context builder e módulos leves/tratados como confiáveis |
| Remote | Adapter cliente chama serviço independente via contrato de rede | OCR, processamento vetorial pesado, Model Gateway compartilhado, serviços que escalam separadamente |
| External provider | Adapter local ou remoto consome banco, API ou serviço gerenciado | Pinecone, Qdrant remoto, LLM API, object storage |
| Isolated execution | Serviço/worker com isolamento apropriado para tarefas autorizadas | Sandbox e workloads não confiáveis |

`Embedded` não significa necessariamente sem Internet: o módulo pode chamar um provider externo. `Remote` pode ser outro container na mesma máquina, não necessariamente nuvem. Um Dockerfile por módulo não implica que todos os módulos serão iniciados como containers distintos. Um serviço remoto também não é automaticamente um microserviço bem delimitado.

### 15.2. Transportes

| Comunicação | Padrão inicial | Considerações |
|---|---|---|
| Dentro do processo | Chamadas de função e DTOs | Menor overhead; sem isolamento entre plugins; DI. |
| Entre serviços | HTTP/JSON com OpenAPI | Simples de testar, documentar e integrar; autenticação, deadlines e context propagation. |
| Alto volume ou streaming específico | gRPC/Protobuf (opcional) | Só após necessidade mensurada; contratos e tooling adicionais. |
| Eventos/jobs | Fila/broker (fase posterior) | Entrega, deduplicação, backpressure, ordenação e persistência explícitas. |
| Ferramentas externas | MCP ou adapter de API | Negociar protocolo e capacidades; não obrigar todos os módulos a usar MCP. |

Não misturar o transporte com a lógica funcional. O mesmo caso de uso pode ter dois entrypoints: registro in-process e servidor HTTP. O adapter remoto implementa a mesma porta consumida pelo runtime. Testes de conformidade validam semântica e erros; a rede acrescenta falhas e latência, portanto equivalência não significa comportamento operacional idêntico.

### 15.3. Empacotamento e desenvolvimento local

- Monorepo com pacotes independentes, `pyproject.toml`, versões e dependências declaradas. Python é a linguagem escolhida para todo código de aplicação, incluindo CLI, runtime e módulos de IA. Não há interface web; o framework HTTP interno será escolhido por ADR.
- Dockerfile para módulos implantáveis como serviço e imagem do runtime com plugins selecionados. Usar builds reproduzíveis, bases confiáveis e dependências fixadas; evitar imagens com segredos e dependências desnecessárias.
- Docker Compose para topologia local; DNS interno por nome do serviço, portas internas não publicadas por padrão, volumes de dados explícitos, healthchecks, dependências de startup e shutdown ordenado. `depends_on` não substitui tratamento de falhas em runtime.
- O Composer pode gerar Compose a partir de seleção validada; profiles podem ajudar com opções conhecidas, mas o catálogo dinâmico não deve ficar limitado a profiles escritos à mão.
- Separar configuração de desenvolvimento, teste e produção. Defaults locais devem privilegiar simplicidade e acesso restrito à máquina/rede autorizada.

Exemplo de topologia (não é arquivo Compose executável):

```text
harness-runtime (Core + Agent Execution + Context Engineering + adapters)
    ├── HTTP → model-gateway (opcional, se remoto)
    ├── HTTP → vector-processing (opcional, se remoto)
    ├── provider API → qdrant (ou outro banco configurado)
    ├── MCP → servidores externos autorizados
    ├── API → sandbox isolado (quando habilitado)
    └── OTLP → otel-collector (quando configurado)
```

### 15.4. Deployment em GCP, AWS e Kubernetes

| Destino | Uso recomendado |
|---|---|
| GCP Cloud Run Services | Runtime/API e módulos HTTP stateless, como gateway ou processamento compatível. Plugins embedded vão na imagem do serviço; módulos remotos podem ser serviços distintos e escalar separadamente. |
| GCP Cloud Run Jobs | Ingestão, reindexação e processamento em lote que terminam; worker pools quando houver necessidade e suporte/configuração apropriados. |
| AWS ECS/Fargate | Serviços e workers em containers, inclusive runtime de agentes; tarefas separadas para escala independente. |
| AWS Lambda | Operações curtas e compatíveis com invocação de função; imagem precisa obedecer ao runtime Lambda; não é um servidor de containers genérico nem destino padrão para loops longos. |
| Kubernetes | Alternativa para topologias complexas, requisitos de rede/escala/isolamento e controle operacional; não exigido no MVP. |

Cloud Run pode suportar mais de um container por instância em certas configurações, mas sidecars compartilham a unidade de escala do serviço; não equivalem a serviços independentes. Uma imagem Docker normal de API não é automaticamente compatível com Lambda. Para Lambda convencional, respeitar o limite máximo documentado de 900 segundos por invocação e demais requisitos de runtime; confirmar limites e opções atuais antes do deployment. Processamento não pode depender da sobrevivência de memória/disco local efêmero entre instâncias.

Bancos persistentes, storage de objetos, state stores e segredos devem ser recursos apropriados, locais com volumes ou gerenciados conforme ambiente. Não implantar um banco durável em filesystem efêmero de serviço serverless. Um Sandbox requer infraestrutura de isolamento compatível; não assumir que Cloud Run/Lambda permitem iniciar containers aninhados ou fornecem automaticamente o nível de isolamento requerido.

Infraestrutura como código: Terraform recomendado para GCP/AWS, Compose para local, Helm/manifests para Kubernetes quando necessário. Usar ambientes e estados separados, revisão de planos, imagens por digest em produção, identity-based access, backups, observabilidade, limites de escala/custo e procedimento de rollback. O chat gera proposta/plano, mas aplicação exige autorização explícita e credenciais do operador, nunca do agente de tarefas por padrão.

## 16. Harness Composer e CLI — composição determinística, lifecycle e sessão

### 16.1. Responsabilidades e fronteiras

A CLI é o único ponto de interação humana do produto. Recomenda-se Typer para comandos, Questionary para seleção e Rich para renderização, sem frontend JS. `getpass` para entrada mascarada; `tomllib` para leitura; Pydantic e JSON Schema para validação. Composer é biblioteca Python sem LLM, reutiliza resolver do Core e separa: catálogo, bundles, formulário de configuração, geração de spec, composição/validação, planejamento de alteração, deployment e rollback. A CLI nunca implementa diretamente lógica de ingestão, retrieval ou execução de código. APIs de serviço permanecem internas e autenticadas. A CLI remota acessa o runtime por adapter de sessão, não envia texto para um agente de composição.

### 16.2. Comandos públicos (contrato de UX)

| Comando | Semântica |
|---|---|
| `harness init` | Wizard de criação; nome, catálogo, seleção, dependências, perfis/providers, parâmetros e ambiente. Gera spec e lock após confirmação. |
| `harness catalog` | Lista módulos, bundles, versões, descrições e modos suportados, sem importar código não confiável. |
| `harness add [module]` | Acrescenta módulo/bundle à composição parada; sem argumento abre seleção. |
| `harness remove [module]` | Remove módulo/bundle da composição parada; confirma dependentes e preserva dados. |
| `harness configure` | Reconfigura providers, políticas, credenciais por referência e parâmetros de composição parada. |
| `harness validate` | Verifica schema, dependências, bindings, compatibilidade; checagem de credenciais/health opcional e distinta de validação estrutural. |
| `harness plan` | Mostra diff e plano de build/deployment sem aplicar mudanças. |
| `harness build` | Prepara dependências, imagens e artefatos necessários; não inicia sessão. |
| `harness start` | Valida composição, verifica build atual, inicia e aguarda readiness, abre sessão natural com agente. |
| `harness stop` | Solicita cancelamento/encerramento controlado dos recursos pertencentes ao harness, sem excluir dados. |
| `harness status` | Mostra estado, saúde e versão efetiva dos módulos. |
| `harness logs` | Mostra eventos/logs sanitizados por sessão/run/serviço. |
| `harness doctor` | Diagnostica dependências, runtime, credenciais ausentes, conectividade, Docker e incompatibilidades sem modificar estado. |

Não criar comandos públicos `harness chat`, `harness run` ou `harness ingest`. `run` continua sendo método interno do Agent Execution; `documents.ingest` e `knowledge.retrieve` são capacidades, não comandos CLI. Não exigir que o usuário saiba nomes de tools. Comandos de infraestrutura permanecem determinísticos; o agente não possui ferramentas para instalar/remover plugins, escalar privilégios ou provisionar cloud. Uma CLI não interativa para configuração via spec pode ser extensão futura, sem criar comandos de tarefa.

### 16.3. Seleção e configuração orientadas a schemas

1. Ler manifestos declarativos do catálogo antes de carregar plugins; distinguir disponível no catálogo, instalado, habilitado, pronto e autorizado.
2. Mostrar módulos e bundles descobertos; perfil agentic inclui obrigatoriamente Core, Agent Execution e Model Gateway. Segurança essencial sempre ativa; observabilidade básica sempre instrumentada. Mostrar opcionais e motivos da seleção automática.
3. Expandir bundle e dependências, verificar providers/modos e versões. Apresentar alternativas reais em caso de ambiguidade; não inventar funcionalidades.
4. Gerar perguntas a partir de schemas: string, inteiro, boolean, enum, lista, objetos e referências de segredo; defaults e campos requeridos; validação de constraints e mensagens amigáveis. Campos condicionais por provider/modo devem ser declarativos; tipos não suportados dão diagnóstico. Não executar scripts vindos de schema.
5. Pedir credenciais apenas quando necessárias ao provider. Usar entrada mascarada, variável de ambiente, keyring ou secret manager; persistir apenas referência. Não incluir valor em TOML, lock, histórico do terminal, argumentos, logs, traces, Dockerfile ou imagem. Planejamento offline não requer API key.
6. Mostrar spec, dependências, recursos, permissões e destino de implantação antes da confirmação. Nenhuma chamada ao LLM para recomendar/selecionar módulos.

### 16.4. Configuração declarativa (exemplo)

```toml
[harness]
name = "document-agent"
profile = "agentic"
[deployment]
profile = "local_embedded"
[bundles.knowledge_management]
enabled = true
[modules.agent_execution]
mode = "embedded"
max_iterations = 12
max_tool_calls = 20
[modules.model_gateway]
mode = "embedded"
implementation = "litellm"
model = "configured-model"
credential_ref = "MODEL_API_KEY"
[modules.document_ingestion]
mode = "embedded"
chunking_strategy = "recursive"
[modules.retrieval_engine]
mode = "embedded"
[modules.vector_storage]
mode = "embedded"
provider = "qdrant"
collection = "general"
[modules.observability]
mode = "embedded"
exporter = "otlp"
endpoint_ref = "OTEL_EXPORTER_OTLP_ENDPOINT"
[embedding_profiles.general_multilingual]
provider = "local"
model = "configured-multilingual-model"
model_revision = "pinned-revision"
dimensions = 768
normalization = "l2"
distance_metric = "cosine"
[collections.general]
embedding_profile = "general_multilingual"
[bindings]
"model.generate" = "model_gateway"
"vector.upsert" = "vector_storage"
"vector.search" = "vector_storage"
"documents.ingest" = "document_ingestion"
"knowledge.retrieve" = "retrieval_engine"
[security]
default_decision = "deny"
allowed_capabilities = ["documents.ingest", "knowledge.retrieve"]
```

Exemplo ilustrativo, valores e versões devem ser escolhidos na implementação; `allowed_capabilities` não substitui autorização interna por identidade, fonte, coleção, tenant e escopo de escrita. O spec efetivo inclui módulos obrigatórios e expandidos. `harness.lock.toml` fixa catálogo, bundles, versões de pacotes/contratos, bindings, perfil, imagens/digests e hash da spec; lock Python de dependências é artefato distinto. Mudanças em perfis de embeddings podem exigir migração do índice. Não gravar segredos. Usar caminhos por harness, não configuração global mutável de todos os projetos.

### 16.5. Lifecycle e reconfiguração transacional

Estados: `unconfigured`, `configured`, `building`, `built`, `starting`, `running`, `stopping`, `stopped`, `failed`, `degraded`; separar estado desejado, estado observado, versão ativa e build disponível. `add`, `remove`, `configure` exigem estado parado confirmado (inclusive runtime remoto), sem runs ativos. Bloquear concorrência de mudanças com lock por harness; recuperar lock abandonado com verificação de processo/lease. Não implementar hot reload inicialmente.

Fluxo de mudança: carregar versão anterior → criar draft → expandir bundle/dependências → validar contratos/providers → calcular diff de módulos, permissões e artefatos → confirmação → preparar artefatos em staging → gravar spec/lock de forma atômica ou por geração com ponteiro atômico → marcar build stale quando necessário → iniciar apenas sob comando. Se falhar, manter versão anterior válida e limpar apenas recursos transitórios pertencentes à tentativa. Diferenciar falha de build de falha de runtime; conservar logs sanitizados e diagnóstico. Não destruir volumes, bases, documentos ou serviços compartilhados. `remove` desativa módulo na composição; dados e instalação em cache podem permanecer. Remover membros do bundle implica remover grupo inteiro; mostrar dependentes externos; nunca remover Core/Agent Execution/Model Gateway no perfil agentic. Mudança de provider/índice requer migração explícita. Rollback não reverte automaticamente writes externos nem migrações irreversíveis.

`start` pode executar validação/planejamento/build faltante de forma conveniente, mas ações que alterem infraestrutura, custo ou permissões precisam confirmação explícita; não provisionar cloud silenciosamente. Inicializar na ordem do grafo técnico, aguardar health/readiness, registrar snapshot e abrir sessão; falha de dependência obrigatória impede sessão pronta e encerra recursos recém-criados em ordem inversa. `stop` cancela/draina tarefas com timeout, salva estado quando configurado, finaliza módulos e encerra somente recursos próprios. Serviços externos gerenciados e volumes persistem; cloud pode manter recursos com custo, informar claramente. Em embedded, sair da sessão pode encerrar o processo e seus recursos; em Docker/cloud, `/exit` desconecta e `stop` encerra recursos gerenciados conforme perfil. Não confiar em PID file como único sinal de saúde.

### 16.6. Sessão natural e autonomia

```text
$ harness init
[seleção e configuração de funcionalidades pelo usuário]
$ harness build
$ harness start
[Core, módulos e Agent Loop prontos]
You > Ingira os documentos da pasta ./documents na base geral.
Agent > [invoca documents.ingest; apresenta relatório real]
You > Consulte as regras de cancelamento nesses documentos.
Agent > [invoca knowledge.retrieve; responde com evidências]
You > /exit
$ harness stop
$ harness add mcp_gateway
$ harness start
```

A CLI mantém entrada/saída, renderização de status, cancelamento (Ctrl+C), aprovação humana e sessão. `/exit` e opcionalmente `/help` são comandos de controle da sessão, não de tarefa; nenhum roteamento fixo por palavras-chave. Agent Execution possui Session State e Execution State separados; cada mensagem de tarefa tem run_id e orçamento próprios, associados a session_id. Conversa anterior é mantida conforme limite/política de retenção, independentemente do módulo de memória persistente. Checkpoint é para retomada de run interrompido; resume somente sob composição compatível e autorização revalidada. Não confundir histórico com memória de longo prazo. Se ferramenta ausente, negada ou indisponível, responder com diagnóstico e orientar configuração pelo operador depois de parar; não instalar automaticamente. Relatar efeitos confirmados, falhas parciais e referências.

### 16.7. Workflows determinísticos e observabilidade

`documents.ingest` é o workflow interno da feature; `knowledge.retrieve` coordena o pipeline de recuperação. Outros workflows multi-módulo podem existir em `workflows/` e ser registrados por manifesto quando suas dependências estiverem prontas. Cada workflow usa Invocation Gateway ou portas autorizadas, propagando contexto, deadline e idempotência. Agent Loop escolhe capacidade de alto nível e avalia o retorno; não decide o algoritmo de chunking, o modelo de embedding ou cada etapa de um batch. Emitir eventos de progresso sanitizados (`run.started`, `tool.started`, `ingestion.progress`, `run.completed`, etc.) para CLI/telemetria; não expor raciocínio privado. Testar autonomia com fake LLM e cenários reais opt-in; não confundir simulação com execução.

## 17. Catálogo funcional inicial e evolução

A tabela é uma referência de nomenclatura e fronteiras, **não uma lista fechada**. O Agent Loop e o Core são prioritários; demais módulos devem ser desenvolvidos conforme casos de uso reais.

| Módulo | Responsabilidade / capacidades internas possíveis | Prioridade proposta |
|---|---|---|
| Harness Core | Registry, resolver, DI, lifecycle, políticas, hooks, invocation gateway | Fundação |
| Agent Execution | Bounded loop, estratégias, seleção, dispatcher, estado | Fundação |
| Model Gateway | LiteLLM/adapters, routing, fallback, budgets, streaming | Primeira fatia |
| Observability | OTel, tracing, logs, métricas, exporters | Instrumentação desde o início |
| Security | Identidade, RBAC/ABAC, guardrails, auditoria, aprovações | Enforcement desde o início |
| MCP Gateway | Host/clients, tool discovery, server opcional | Inicial conforme caso de uso |
| Document Ingestion | Loaders, OCR, parsing, chunking, embeddings, metadata, persistência por contrato | Harness documental |
| Vector Storage | Adapters Qdrant, Pinecone, Weaviate, pgvector | Harness documental |
| Retrieval Engine | Busca textual/híbrida, reranking, filtros | Harness documental |
| Context Engineering | Seleção, pruning, compression, montagem | Evolução do runtime |
| Memory Management | Memórias e persistência configuráveis | Evolução do runtime |
| Workspace / File Management | Leitura, patches e persistência | Harness de código/documentos |
| Sandbox | Execução isolada e limites | Harness de código |
| Reliability | Checkpoints, recuperação, circuit breaker | Conforme criticidade |
| Infrastructure | Queues, worker pool, backpressure, admission control | Conforme carga |
| Evaluation | Golden dataset, qualidade de retrieval e agentes, regressão | Evoluir com cada entrega |
| Knowledge Graph / Ontologies | Ontologias, grafos, relacionamentos; distinto do bundle knowledge_management | Extensão futura |
| Human Interaction | Approval gates, feedback, revisão | Básico desde ações sensíveis; módulo avançado futuro |
| Workflow Execution | Pipelines determinísticos, jobs, tarefas agendadas | Conforme necessidade |

Categorias, estratégias e providers também são extensíveis. Adicionar uma funcionalidade não deve exigir alteração de uma enumeração central ou de uma tela específica, se ela utiliza tipos de extensão já suportados. Novos comportamentos podem exigir uma porta ou hook adicional; não prometer extensibilidade ilimitada sem evolução do SDK/Core.

## 18. Exemplos de composições e fluxos reais

### 18.1. Harness de consulta a documentos já indexados

Componentes: Core, Agent Execution, Model Gateway e bundle Knowledge Management completo (Document Ingestion, Retrieval Engine e Vector Storage), com perfil de embeddings compatível. Nesta composição, a ingestão pode estar desautorizada e nunca ser invocada; não é necessário reingerir documentos. Segurança básica e instrumentação sempre presentes; Memory e Context Engineering avançados opcionais.

```mermaid
sequenceDiagram
    participant U as Usuário
    participant A as Agent Loop
    participant R as Capability Registry
    participant M as Model Gateway
    participant K as Retrieval Engine
    participant V as Vector Storage
    U->>A: Consultar informação
    A->>R: Listar capacidades autorizadas
    R-->>A: knowledge.retrieve
    A->>M: Contexto e tool schema
    M-->>A: Solicitação knowledge.retrieve
    A->>K: Invocação validada
    Note over K: Embed query + filtros autorizados
    K->>V: Busca vetorial
    V-->>K: Resultados
    K-->>A: Trechos e referências
    A->>M: Resultados recuperados
    M-->>A: Resposta final
    A-->>U: Resposta com referências
```

O diagrama omite o Invocation Gateway e o adapter de query embedding para simplificação, mas ambos devem ser utilizados na implementação. Sandbox não é necessário para mera consulta. Banco vetorial isolado não é suficiente para responder em linguagem natural via agente; precisa de modelo e mecanismo de busca compatível, a menos que haja uma API determinística que dispense o agente.

### 18.2. Harness de programação

Componentes: Core, Agent Execution, Model Gateway, Workspace/File Management, Sandbox isolado e políticas apropriadas. MCP, Memory e conhecimento vetorial são opcionais.

Fluxo possível: descobrir ferramentas → ler arquivo autorizado → obter contexto → propor diff → validar política e aprovação quando exigida → aplicar mudança no workspace permitido → validar/testar em ambiente isolado → devolver resultado, alterações e limitações. Se Sandbox estiver ausente, não alegar execução de testes; oferecer o resultado permitido e indicar a capacidade ausente. Não é necessário usar retrieval se a tarefa pode ser resolvida lendo diretamente os arquivos autorizados.

### 18.3. Harness que recupera e modifica um texto

Componentes: os de consulta, mais acesso ao documento original e operação autorizada de edição. O agente pode primeiro consultar o índice e depois chamar `file.read`/`file.apply_patch` ou uma ferramenta de edição específica; Sandbox só é necessário se a tarefa envolver execução que exija isolamento. Validar versão do documento e reindexar a nova versão por workflow quando aplicável. Retornar referência ao artefato final e status real da atualização.

### 18.4. Adição futura de módulo de ontologias

Criar manifesto, contratos e implementação para `ontology.query`/`graph.query`; declarar schemas, providers, dependências e políticas. Instalar e aprovar a composição; inicializar e registrar; o Agent Loop descobre a ferramenta e pode selecioná-la quando relevante. Se o contrato de tool existente for suficiente, nenhum import específico ou `if module == ontology` deve ser introduzido no loop. O teste de aceitação deve demonstrar exatamente essa extensibilidade.

## 19. Organização proposta do monorepo

A árvore canônica e o padrão de pacote estão na Parte II, seções 1.1–1.5; são únicos para evitar divergência. Core e SDK são pacotes Python independentes; features seguem layout `src` com manifestos, schemas, entrypoint, adapters, README e testes. `packages/embedding_runtime` é biblioteca, `composer` é Control Plane determinístico e `apps/cli` é a única interface humana. Cada feature que suporta remote tem Dockerfile e API interna, sem duplicar lógica de negócio. Workflows externos ao módulo ficam em `workflows/`, mas o pipeline de ingestão pertence a `document_ingestion`.

## 20. Testes, avaliação e integração contínua

### 20.1. Estratégia de testes

| Tipo | Verificações |
|---|---|
| Unitário | Resolver, policies, estado do loop, limites, schema, estratégias e regras isoladas; mocks de LLM e providers. |
| Contrato | Mesmas operações e semântica de erro para providers compatíveis; lifecycle, versions, DTOs. |
| Integração | Local adapter vs remote, banco real de teste, MCP de teste, propagação de trace e configuração. |
| E2E | Harness documental e de código; instalação/registro de nova funcionalidade, ausência de capacidade, cancelamento e erros. |
| Segurança | Negativa por padrão, isolamento entre usuários/tenants, tool inexistente, dados externos maliciosos, aprovação, redaction, segredo ausente. |
| Resiliência | Falha de provider, timeout, retry, duplicação, indisponibilidade do coletor, restart e recuperação de checkpoint. |
| Performance | Latência por etapa, throughput, memória, custo, quantidade de chamadas, impacto da instrumentação e de comunicação remota. |

Testes de LLM devem combinar respostas simuladas determinísticas para verificar o runtime com avaliações reais controladas da seleção de ferramentas e qualidade. Teste real pode variar e não substitui testes de contrato. Registrar versão do modelo, dataset, configuração, seed quando suportado e critérios. Não enviar dados sensíveis em fixtures nem usar credenciais reais em PRs não confiáveis.

### 20.2. Avaliação de agentes e RAG

- Golden dataset com tarefas, capacidades esperadas, referências de documentos e resultados verificáveis; separar treino/ajuste de avaliação.
- Agent: sucesso da tarefa, seleção correta de tools, precisão de argumentos, ações indevidas, recuperação de falhas, iterações, custo e duração.
- Retrieval: recall@k, MRR, nDCG, relevância, filtros corretos e referências; medir por camada (retrieval vs geração).
- Geração: groundedness/faithfulness, correção, cobertura, qualidade das citações e tratamento de informações insuficientes.
- LLM-as-judge apenas como complemento calibrado com avaliações humanas ou critérios objetivos; não usar como autorização de segurança.
- Testes de regressão, ablação e comparação com baseline para justificar novas estratégias. Definir thresholds após conhecer o dataset/workload.

### 20.3. CI/CD e qualidade de engenharia

Pipeline de PR: format/lint, type check, validação de manifestos e schemas, testes unitários/contratos, verificação de dependências proibidas entre módulos, scans de segredos e dependências, build/teste de imagens afetadas. Integrações pesadas em job separado conforme custo e infraestrutura disponível. Publicar artefatos versionados e imagens rastreáveis a commits após aprovação. Revisar migrations, compatibilidade, IaC plan, SBOM e provenance quando aplicável. Produção com rollback e mudanças progressivas conforme ambiente.

## 21. Roadmap de implementação incremental

A Parte II deste documento contém as 48 etapas detalhadas (00–47), preservando a ordem Core → Agent Execution → Model Gateway → demais módulos. O primeiro runtime agentic utiliza fake model; depois provider real e sessão CLI. A fatia documental reúne Document Ingestion, biblioteca compartilhada, Vector Storage, Retrieval Engine e bundle. Composer determinístico, wizard, add/remove, deployment remoto e cloud são incrementos posteriores; nenhum agente de composição nem frontend. Ruff, pytest e critérios de aceitação são obrigatórios em toda etapa. Não iniciar todas as funcionalidades simultaneamente.

## 22. Critérios de aceitação da arquitetura (Definition of Done)

Uma primeira versão validada precisa demonstrar as propriedades abaixo, não apenas apresentar diagramas:

- [ ] Core não importa implementações concretas dos módulos de negócio.
- [ ] Manifestos e contratos são validados; versões incompatíveis, dependências ausentes e ciclos de inicialização são identificados com diagnóstico.
- [ ] Agent Loop utiliza Model Gateway por contrato e não conhece SDKs específicos de modelos.
- [ ] Novo módulo de teste com capacidade inédita é descoberto, registrado, autorizado e utilizado sem alterar Core/Agent Loop, desde que respeite o contrato existente.
- [ ] Ferramentas ausentes, não expostas ou não autorizadas não podem ser executadas por chamadas inventadas do modelo.
- [ ] Run possui limites de iteração, chamadas, tempo e consumo; erros e cancelamentos possuem status final explícito.
- [ ] Pipeline documental realiza extração, chunking, vetorização, persistência e busca com referências e filtros de acesso aplicados.
- [ ] Módulo funcional agrupa estratégias relacionadas; troca de provider compatível não exige mudar o consumidor do contrato.
- [ ] Ações de escrita possuem controle de escopo, idempotência/gestão de conflito quando necessário e aprovação de acordo com a política.
- [ ] Execução de código não confiável ocorre apenas em ambiente de isolamento adequado, sem acesso administrativo ao host.
- [ ] Traces correlacionam etapas locais e remotas; métricas e logs permitem identificar gargalos; conteúdo sensível não é capturado por padrão.
- [ ] Um módulo suporta modo embedded e remote com testes de conformidade; rede indisponível resulta em erro controlado.
- [ ] Configuração e lockfile permitem reproduzir a composição; Compose/plano de deployment é gerado deterministicamente e validado.
- [ ] Operador revisa mudanças de infraestrutura e permissões; nenhum LLM participa da composição ou aplicação da infraestrutura.
- [ ] Testes unitários, integração, segurança e E2E relevantes executam em CI e protegem as decisões arquiteturais.

- [ ] CLI descobre módulos via metadados e gera perguntas sem lista fixa; não usa LLM durante composição.
- [ ] `harness start` abre sessão natural com múltiplos turnos; ingestão e retrieval são chamadas de alto nível, não comandos públicos.
- [ ] Selecionar qualquer membro do bundle inclui os três; remoção propõe conjunto completo e preserva dados; não cria ciclos técnicos.
- [ ] Biblioteca de embeddings é compartilhada e não aparece como plugin; incompatibilidade de perfil bloqueia operação mesmo com dimensão igual.
- [ ] add/remove/configure somente parado, com diff, confirmação, versão/lock e rollback; reinício expõe novas capacidades sem hot reload.
- [ ] Modelo ausente, ferramenta negada e falha parcial geram status real; sessão/serviços terminam sem apagar dados persistentes.

Estes critérios são cumulativos conforme as fases: não bloquear Fase 1 por uma funcionalidade de Fase 5 ainda não construída.

## 23. Diretrizes explícitas para agentes de programação

Ao utilizar este documento com agentes de código, considerar as seguintes instruções normativas:

1. Antes de modificar código, ler este documento, os ADRs relevantes, contratos existentes, manifesto e testes do módulo. Identificar a fronteira que será afetada.
2. Trabalhar na menor fatia funcional possível. Não criar microserviços, frameworks, providers, classes abstratas ou dependências sem necessidade comprovada.
3. Projetar contrato público e testes de conformidade antes de integrar implementações concretas; utilizar contratos existentes quando adequados.
4. Não inserir dependências específicas de módulos no Core ou no Agent Loop. Novas tools devem ser registradas por mecanismos de descoberta/registro e bindings declarativos.
5. Manter estratégias relacionadas dentro do mesmo módulo funcional. Não separar extração, OCR, chunking e ingestão em plugins; manter biblioteca interna de embeddings compartilhada com Retrieval Engine e storage separado.
6. Não confundir módulo instalado, capacidade registrada, capacidade autorizada e ação selecionada pelo modelo. Aplicar as quatro verificações quando pertinentes.
7. Não transformar validação, autorização, limites de execução ou resolução de dependências em decisões exclusivas do LLM.
8. Implementar instrumentação nos limites relevantes e propagação de contexto; não registrar segredos, conteúdos sensíveis ou raciocínio privado do modelo por padrão.
9. Não executar operações de infraestrutura, instalar plugins externos, modificar permissões ou acessar recursos fora do escopo autorizado pelo operador.
10. Evitar duplicação de lógica entre plugin e API. Se houver modo remoto, compartilhar caso de uso e testar ambos os adapters.
11. Tratar erros de rede, retry, deadline, cancelamento, estado e efeitos de escrita explicitamente; não ocultar falhas com retornos de sucesso falsos.
12. Não adicionar serviços ou tecnologias ao projeto apenas porque aparecem em exemplos deste documento. Implementar primeiro um provider e validar a abstração.
13. Atualizar manifesto, schemas, testes, documentação e ADR quando alterar contrato, configuração ou comportamento arquitetural.
14. Entregar resumo das mudanças, arquivos afetados, testes efetivamente executados, limitações e decisões pendentes. Não afirmar que testes passaram se não foram executados.
15. Se a tarefa conflitar com a arquitetura, indicar o conflito e propor ADR antes de introduzir uma mudança estrutural; não redefinir a visão do produto silenciosamente.

Recomenda-se que `AGENTS.md` e `CLAUDE.md` apontem para este arquivo como fonte comum das diretrizes, mantendo instruções curtas e operacionais específicas do repositório. Não manter cópias divergentes da arquitetura nesses arquivos. A forma de carregamento de instruções dos agentes deve ser verificada conforme a ferramenta e versão utilizadas.

## 24. Decisões ainda abertas e limites desta proposta

As seguintes escolhas são recomendações de projeto, não decisões tomadas pelo usuário de maneira definitiva:

| Tema | Ponto de partida | Validação necessária |
|---|---|---|
| Linguagem/runtime | Python 3.12 como baseline para todo código de aplicação | Dependências, tooling, concorrência e ambiente alvo. |
| Framework HTTP | API com OpenAPI; framework a escolher | Testes, custo e portabilidade. |
| Primeiro banco vetorial | Um único adapter inicialmente (Qdrant é candidato) | Caso de uso, execução local, filtros, índices e custos. |
| Primeiro embedding | Um modelo multilíngue compatível com português e inglês | Qualidade, dimensão, licença, hardware e latência. |
| Model Gateway | LiteLLM candidato | Compatibilidade com tool calling, políticas e modelos escolhidos. |
| Autenticação/Policy engine | Interfaces e enforcement mínimo | Perfil pessoal vs multi-tenant; IdP e requisitos de auditoria. |
| Sandbox | Serviço de isolamento separado | Threat model e infraestrutura capaz de satisfazer isolamento. |
| Estado durável | SQLite local / storage apropriado em produção | Concorrência, durabilidade, requisitos de retomada. |
| Transportes | HTTP primeiro; gRPC/mensageria sob demanda | Medições de workload e complexidade. |
| Nuvem | Cloud Run ou ECS/Fargate primeiro | Custo, segurança, limites, topologia e região. |
| Licença e distribuição | **Decidido:** PolyForm Noncommercial 1.0.0; nenhuma contribuição externa é aceita (ADR 0003). | Licenças de dependências, quando entrarem as primeiras de terceiros. |

A proposta assume prioridade inicial em facilidade de instalação, extensibilidade, execução local e baixo acoplamento, com expansão distribuída quando necessária. Não foram realizados benchmarks, implementação, testes de segurança ou validação de infraestrutura. O documento deve evoluir conforme evidências concretas, não ser tratado como garantia de viabilidade de cada combinação de tecnologia.

## 25. Referências técnicas oficiais

Links herdados dos documentos anteriores para consulta durante a implementação; não foram revalidados nesta revisão; padrões de arquitetura e demais decisões acima constituem a proposta do projeto. Fixar versões das dependências e da especificação MCP ao implementar. A documentação externa pode mudar.

- Python Packaging User Guide — [Creating and discovering plugins](https://packaging.python.org/en/latest/guides/creating-and-discovering-plugins/) e [Entry points specification](https://packaging.python.org/en/latest/specifications/entry-points/).
- OpenTelemetry — [Context propagation](https://opentelemetry.io/docs/concepts/context-propagation/), [Collector](https://opentelemetry.io/docs/collector/) e [Components](https://opentelemetry.io/docs/concepts/components/).
- MCP — [Documentação e especificação oficial no repositório](https://github.com/modelcontextprotocol/modelcontextprotocol), [documentação de arquitetura](https://github.com/modelcontextprotocol/docs/blob/main/docs/concepts/architecture.mdx) e [SDK Python](https://py.sdk.modelcontextprotocol.io/get-started/first-steps/).
- LiteLLM — [Router e Load Balancing](https://docs.litellm.ai/docs/routing), [Router concepts](https://docs.litellm.ai/docs/router/learn/concepts) e [Retries, fallbacks and cooldowns](https://docs.litellm.ai/docs/router/learn/reliability).
- Docker — [Networking in Compose](https://docs.docker.com/compose/how-tos/networking/) e [Compose profiles](https://docs.docker.com/compose/how-tos/profiles/).
- Google Cloud — [Cloud Run documentation](https://docs.cloud.google.com/run/docs), [Container runtime contract](https://docs.cloud.google.com/run/docs/container-contract) e [Cloud Run jobs](https://docs.cloud.google.com/run/docs/create-jobs).
- AWS — [Lambda container images](https://docs.aws.amazon.com/lambda/latest/dg/images-create.html), [Lambda timeout](https://docs.aws.amazon.com/lambda/latest/dg/configuration-timeout.html), [ECS task definitions for Fargate](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/task_definition_parameters.html) e [Fargate or Lambda decision guide](https://docs.aws.amazon.com/decision-guides/latest/decision-guides/fargate-or-lambda.html).

---

**Síntese final:** o Harness Core é a fundação extensível; o Agent Execution é o motor agentic prioritário; os módulos funcionais representam responsabilidades de alto nível e podem incorporar novos providers e estratégias. A CLI e o Composer determinístico permitem montar arquiteturas variadas a partir de um catálogo vivo. Contratos, políticas, descoberta dinâmica, observabilidade e adapters garantem que o conjunto possa evoluir de um runtime local simples para uma implantação distribuída, sem exigir que o modelo conheça ou controle diretamente a infraestrutura.

---

# Parte II — Roadmap de implementação incremental em Python

**Versão:** 0.2.0 | **Status:** roteiro normativo incremental | **Referência:** Parte I deste arquivo.

> Objetivo: orientar a construção do projeto desde o primeiro arquivo até uma versão utilizável, testada, extensível e implantável. Este roteiro é destinado ao desenvolvedor e aos agentes de programação (Codex e Claude Code). Cada etapa representa uma entrega pequena, com fronteiras, testes e critérios verificáveis. Não implementar tudo de uma vez.

## 1. Estrutura do monorepo

### 1.1. Estrutura-alvo (evolutiva, não criar todas as pastas no início)

```text
harness-platform/
├── README.md
├── LICENSE                        # PolyForm Noncommercial 1.0.0
├── CONTRIBUTING.md                # informa que contribuições externas não são aceitas
├── AGENTS.md
├── CLAUDE.md
├── agent-docs/                    # documentos de referência (este arquivo) e diário de bordo
├── .github/workflows/ci.yml       # CI único (ADR 0003)
├── ci/                            # sinalizadores de gates e avaliadores usados pelo CI
├── pyproject.toml                 # workspace uv, grupo dev fixado, pytest, mypy e cobertura
├── uv.lock                        # lock versionado, atualizado só manualmente
├── .python-version                # 3.12
├── ruff.toml                      # configuração central de lint e formatação
├── .env.example                   # nomes de variáveis, sem credenciais
├── docs/
│   ├── adr/                       # decisões arquiteturais
│   ├── contracts/                 # documentação dos contratos; schemas canônicos no SDK
│   ├── guides/                    # guias de uso e extensão
│   ├── implementation/            # registros das etapas e evidências de testes
│   └── threat_model/              # fronteiras de confiança e políticas
├── sdk/                           # pacote Python independente harness-sdk
│   ├── pyproject.toml
│   ├── src/harness_sdk/
│   │   ├── contracts/             # portas públicas e contratos versionados
│   │   ├── schemas/               # schemas compartilhados empacotados
│   │   ├── models/                # DTOs de fronteira, contexto, descritores
│   │   ├── plugin_sdk/            # interfaces de registro e lifecycle
│   │   ├── testing_sdk/           # doubles e testes reutilizáveis de conformidade
│   │   └── errors.py
│   └── tests/
├── core/                          # pacote harness-core
│   ├── pyproject.toml
│   ├── src/harness_core/
│   │   ├── configuration/
│   │   ├── discovery/
│   │   ├── registry/
│   │   ├── dependency_resolver/
│   │   ├── composition/
│   │   ├── lifecycle/
│   │   ├── invocation/
│   │   ├── policy_enforcement/
│   │   ├── execution_context/
│   │   ├── events/
│   │   ├── hooks/
│   │   ├── telemetry/
│   │   └── diagnostics/
│   └── tests/
├── packages/
│   └── embedding_runtime/         # biblioteca interna; não é plugin
├── features/                      # catálogo aberto de módulos funcionais
│   ├── agent_execution/           # primeiro módulo funcional
│   ├── model_gateway/
│   ├── observability/
│   ├── security/
│   ├── context_engineering/
│   ├── document_ingestion/
│   ├── vector_storage/
│   ├── retrieval_engine/
│   ├── mcp_gateway/
│   ├── memory_management/
│   ├── workspace/
│   ├── sandbox/
│   ├── reliability/               # posteriormente, conforme necessidade
│   ├── infrastructure/
│   ├── evaluation/                # avaliação executável como módulo, se útil
│   └── ...                        # novas funcionalidades independentes
├── workflows/                     # pacote harness-workflows, fluxos não agentic
│   ├── pyproject.toml
│   ├── src/harness_workflows/
│   │   └── ...                    # workflows multi-módulo; ingestão está na feature
│   └── tests/
├── composer/                      # pacote harness-composer (control plane)
│   ├── pyproject.toml
│   ├── src/harness_composer/
│   │   ├── catalog/
│   │   ├── config_generator/
│   │   ├── validator/
│   │   ├── bundles/
│   │   ├── configuration/
│   │   ├── composition_manager/
│   │   ├── change_planner/
│   │   └── deployment_planner/
│   └── tests/
├── apps/
│   └── cli/                       # único frontend: terminal Python
│       ├── pyproject.toml
│       ├── src/harness_cli/
│       │   ├── main.py
│       │   ├── commands/          # init/catalog/add/remove/configure/validate/plan/build/start/stop/status/logs/doctor
│       │   ├── interactive/       # seleção e wizard de configuração
│       │   ├── session/           # shell, controller, entrada/saída e /exit
│       │   ├── rendering/
│       │   ├── credentials/
│       │   └── diagnostics/
│       └── tests/
├── configs/
│   ├── bundles/
│   │   └── knowledge_management.toml
│   ├── examples/                  # exemplos pequenos de configuração
│   └── presets/                   # harness documental, código, pesquisa etc.
├── deployment/
│   ├── docker/
│   ├── gcp/
│   ├── aws/
│   └── kubernetes/                # somente mediante necessidade
├── scripts/                       # automações de desenvolvimento em Python
│   ├── install_profile.py
│   └── check_quality.py
└── tests/                         # testes entre pacotes
    ├── architecture/
    ├── contract/
    ├── integration/
    ├── e2e/
    ├── security/
    ├── performance/
    └── fixtures/
        ├── plugins/
        ├── documents/
        └── model_responses/
```

A árvore é a visão de chegada, não um comando para gerar diretórios vazios. Criar somente os arquivos necessários para a etapa em andamento. Os módulos acima são candidatos de evolução, não um catálogo fixo. Frontend web e agente de composição foram removidos; CLI, APIs internas, Core, SDK, Composer, módulos, testes e scripts de aplicação serão Python. TOML, JSON Schema, YAML de Compose, Dockerfile e infraestrutura declarativa continuam em seus formatos próprios; não converter tudo artificialmente para Python. Serviços de terceiros (Qdrant, coletor, bancos etc.) podem ser escritos em outras linguagens.

### 1.2. Estrutura mínima para começar (etapa 00)

```text
harness-platform/
├── agent-docs/HARNESS_PLATFORM_CONSOLIDATED.md
├── README.md
├── pyproject.toml
├── uv.lock
├── ruff.toml
├── .github/workflows/ci.yml
├── ci/
├── docs/adr/
├── docs/implementation/
├── sdk/
│   ├── pyproject.toml
│   ├── src/harness_sdk/__init__.py
│   └── tests/test_import_sdk.py
├── core/
│   ├── pyproject.toml
│   ├── src/harness_core/__init__.py
│   └── tests/test_import_core.py
└── tests/architecture/test_dependency_direction.py
```

O SDK é criado antes do Core funcional porque fornece os contratos que o Core usa. Isso não altera a prioridade: o Core é o primeiro subsistema da plataforma; Agent Execution é o primeiro módulo funcional. O SDK não é uma feature selecionável. Não iniciar com Docker, APIs, LLM real ou banco vetorial.

### 1.3. Dependência entre pacotes

```mermaid
flowchart TD
    UI[CLI] --> C[Composer]
    UI --> K[Harness Core]
    C --> K
    C --> S[SDK: contratos públicos]
    K --> S
    A[Agent Execution] --> S
    F[Demais módulos funcionais] --> S
    W[Workflows] --> S
    F --> E[Embedding Runtime quando necessário]
    R[Composition Root: bindings] -. injeta .-> A
    R -. injeta .-> F
    K --> R
```

As setas contínuas representam dependência de código, não uma sequência de chamadas. O Core não importa módulos de negócio concretos; o carregamento de plugins autorizados ocorre por descoberta e registro. As features dependem do SDK, não de internals do Core nem de internals umas das outras. Aplicações e composition root realizam o wiring. O Composer reutiliza o resolver do Core por interface pública, sem manter uma segunda implementação. Workflows recebem portas resolvidas, nunca instanciam clientes de bancos por conta própria.

### 1.4. Padrão de cada módulo funcional

Exemplo de um módulo completo, quando suas necessidades justificarem cada pasta:

```text
features/document_ingestion/
├── pyproject.toml                 # pacote harness-document-ingestion
├── README.md
├── Dockerfile                     # apenas quando modo remoto for implementado
├── src/harness_document_ingestion/
│   ├── __init__.py                # API pública mínima; sem I/O durante import
│   ├── manifest.toml              # recurso de pacote; fonte canônica do manifesto
│   ├── config.py                  # validação da configuração específica
│   ├── domain/
│   │   ├── models.py              # modelos e invariantes internos
│   │   └── errors.py              # erros específicos do domínio
│   ├── application/
│   │   ├── service.py             # casos de uso públicos
│   │   └── pipeline.py            # coordenação determinística das etapas
│   ├── ports/                     # abstrações privadas específicas do módulo
│   ├── loaders/
│   ├── classification/
│   ├── extraction/
│   ├── ocr/
│   ├── parsing/
│   ├── preprocessing/            # normalização do texto
│   ├── chunking/                  # estratégias internas
│   ├── embedding_integration/     # integração com biblioteca compartilhada
│   ├── metadata/
│   ├── persistence/
│   ├── deduplication/             # IDs e deduplicação
│   ├── validation/                # dimensionalidade, tamanho, consistência
│   ├── adapters/                  # dependências externas adicionais, se houver
│   ├── schemas/                   # schemas particulares da feature
│   └── entrypoints/
│       ├── plugin.py              # register() e wiring embedded
│       └── api.py                 # entrada remota, quando houver
└── tests/
    ├── conftest.py                # fixtures locais; sem conexão real por padrão
    ├── unit/
    ├── contract/
    ├── integration/
    └── fixtures/
```

O manifesto e os schemas específicos ficam dentro do pacote `src/` para que sejam incluídos também no wheel. Esta é uma concretização do layout conceitual do documento de arquitetura; não manter cópias independentes no topo do módulo. O catálogo lê os recursos como dados; a configuração de build deve incluir esses arquivos. Antes de carregar código, validar origem, compatibilidade e autorização. Para módulos ainda não instalados, o Composer pode ler esses mesmos manifestos a partir de uma fonte de catálogo confiável, sem importar Python.

| Arquivo ou diretório | Regra de implementação |
|---|---|
| `pyproject.toml` | Nome, versão, Python suportado, build backend, dependências diretas, extras por provider e entrypoint. Sem instalar SDKs desnecessários. |
| `manifest.toml` | ID, versão, descrição, compatibilidade, capacidades, dependências, configuração, efeitos, permissões e modos realmente suportados. Não declarar capacidade inexistente. |
| `README.md` | Finalidade, instalação, configuração, exemplos, contratos, limites e comandos de testes. |
| `__init__.py` | Exportações públicas deliberadas; sem rede, inicialização de banco ou carregamento de modelos. |
| `config.py` | Configuração tipada, valores padrão seguros, validação explícita; referências a segredos, nunca valores secretos no manifesto. |
| `domain/` | Regras próprias, sem dependência de FastAPI, Docker, LiteLLM ou bancos. Criar apenas se houver regras próprias. |
| `application/` | Coordenação dos casos de uso; depende de portas, não de adapters concretos. |
| `ports/` | Contratos internos; os contratos públicos entre módulos pertencem ao SDK. |
| `adapters/` | Implementações de portas, tradução de erros e dados; integração com terceiros. |
| `entrypoints/plugin.py` | Registra factories, descritores, bindings e lifecycle. Não implementa a lógica de negócio. |
| `entrypoints/api.py` | Validação e autenticação de entrada, tradução HTTP e chamada ao mesmo caso de uso do modo embedded. |
| `schemas/` | Schemas de configuração e dados particulares; schemas públicos reutilizados do SDK. |
| `Dockerfile` | Imagem de execução independente, quando apropriado; sem segredos, usuário sem privilégios e dependências reproduzíveis. |
| `tests/` | Testes de regras, conformidade, integrações e falhas. Testes não dependem de conta cloud para rodar localmente por padrão. |

Não obrigar todos os módulos a possuir todos esses diretórios. Uma feature simples pode ter `config.py`, `service.py`, `entrypoints/plugin.py`, manifesto e testes. Dividir quando houver responsabilidade real. Evitar `utils.py` e `common.py` como depósitos genéricos; preferir nomes específicos.

### 1.5. Como acrescentar funcionalidades sem alterar o Core

Exemplo futuro: `features/knowledge_graph/`. Criar pacote, implementar contrato existente ou propor novo contrato público justificado, descrever capacidades e dependências no manifesto, registrar entrypoint, implementar serviço e adapters, escrever testes de contrato e integração, incluir o módulo no catálogo e selecioná-lo na composição. A inicialização valida o módulo e publica suas capacidades; o Agent Loop descobre as operações autorizadas e expostas. Não adicionar um `if module == 'knowledge_graph'` ao Core ou ao Agent Loop.

Uma nova estratégia (por exemplo, chunking hierárquico) normalmente entra em `document_ingestion/chunking/`; um novo banco entra em `vector_storage/adapters/`; uma nova responsabilidade coesa pode justificar novo módulo. Novos tipos de extensão que não cabem nos contratos existentes podem exigir evolução do SDK, versionamento e ADR. Não prometer extensibilidade ilimitada sem alterações de contrato.

## 2. Padrões técnicos e ambiente de desenvolvimento

| Tema | Ponto de partida proposto |
|---|---|
| Python | **Decidido:** 3.12 fixo; não haverá suporte a múltiplas versões (ADR 0003). Usar `requires-python` nos pacotes. |
| Empacotamento | Pacotes instaláveis independentes com layout `src`, `pyproject.toml` e setuptools (ou backend equivalente escolhido no início). |
| Ambiente | **Decidido:** workspace uv com `uv.lock` versionado e versões de desenvolvimento fixadas (ADR 0002 e 0003). Não há fluxo paralelo com pip. |
| Contratos | `typing.Protocol`, dataclasses para valores internos, Pydantic para DTOs de fronteira e configuração quando necessário. |
| Manifestos | TOML via `tomllib`; validação tipada; JSON Schema para contratos serializados. |
| Testes | pytest, pytest-cov, fixtures, parametrização e doubles determinísticos. |
| Lint / format | Ruff para ambos; não usar dois formatadores concorrentes. |
| Tipagem | **Decidido:** mypy estrito (ADR 0002). Ruff não substitui type checker. |
| HTTP | FastAPI + cliente HTTP com timeout, inicialmente síncrono para lógica do harness; escolher versão compatível quando implementar. |
| Orquestração | Loop Python sequencial próprio antes de considerar frameworks de agentes. |
| Logs / traces | API estável no SDK e instrumentação central; OpenTelemetry como implementação proposta. |
| Infraestrutura | Docker/Compose quando houver primeira integração que o exija; IaC na etapa cloud. |

A preferência é manter execução de negócio sequencial no MVP. Não introduzir filas, workers assíncronos, paralelismo do agente ou mensageria distribuída antecipadamente. Se um SDK exigir async (por exemplo, transporte MCP ou servidor ASGI), encapsular a exigência no adapter e manter a sequência lógica do loop; não bloquear um event loop com I/O síncrono. A decisão de concorrência futura depende de medições e testes.

### 2.1. Qualidade centralizada com Ruff

Usar `ruff.toml` na raiz, evitando configurações conflitantes em `pyproject.toml` aninhados. Exemplo inicial proposto:

```toml
target-version = "py312"
line-length = 100

[lint]
select = ["E4", "E7", "E9", "F", "I", "B", "UP", "SIM"]

[format]
quote-style = "double"
indent-style = "space"
```

Configurar regras adicionais apenas com justificativa. Não usar exclusões globais para esconder falhas. Revisar alterações automáticas de lint, particularmente quando mudarem semântica. Ruff não testa comportamento, segurança ou contratos.

### 2.2. pytest e organização de testes

Exemplo de configuração da raiz (adicionar somente diretórios existentes às rotas de teste; pytest pode descobrir recursivamente a partir da raiz):

```toml
[tool.pytest.ini_options]
minversion = "8.0"
addopts = "--strict-markers --import-mode=importlib -ra"
markers = [
  "integration: depende de infraestrutura ou integração real",
  "e2e: fluxo completo",
  "external: depende de serviços externos ou credenciais",
  "performance: medição de desempenho",
]
```

Instalar pacotes no ambiente em modo editável durante desenvolvimento; não manipular `sys.path` nos testes para esconder problemas de empacotamento. A descoberta por `importlib.metadata` pode depender da instalação efetiva do pacote; testes de manifestos não substituem testes de instalação do wheel. Evitar nomes duplicados de módulos Python, fixtures globais pesadas e monkeypatch de internals quando uma porta injetável resolve o problema.

| Nível | Onde fica | O que demonstra |
|---|---|---|
| Unitário | Dentro do pacote | Regras puras, erros, invariantes, limites. |
| Contrato | SDK/pacote e `tests/contract/` | Implementações equivalentes respeitam portas e schemas. |
| Arquitetura | `tests/architecture/` | Direção de dependências e fronteiras; sem Core importando features. |
| Integração | Pacote ou `tests/integration/` | Comunicação entre componentes e adapters reais selecionados. |
| Segurança | `tests/security/` e testes locais | Negativas de autorização, isolamento, validação e privacidade. |
| E2E | `tests/e2e/` | Harness composto funciona do input ao resultado. |
| Avaliação | Fixtures/golden datasets | Qualidade de tool calling, recuperação e resposta; separado de unitários. |
| Performance | `tests/performance/` | Latência, throughput, custo e regressões com ambiente registrado. |

Cada bug corrigido recebe teste de regressão. Cada capacidade recebe teste positivo e negativo. Testes de modelo usam respostas simuladas; avaliações com modelo real são explícitas e opcionais no ambiente local. Não confundir cobertura de código com qualidade. **Decidido (ADR 0003):** cobertura mínima de 90% (`fail_under` no `pyproject.toml`), com todos os testes dublados: nenhum teste acessa rede, API ou serviço externo (um guard em `conftest.py` bloqueia sockets). Um teste de wheel constrói SDK e Core, compara o conteúdo com `src/` e instala em ambiente limpo. Ausência de cobertura de um caso crítico não é compensada por porcentagem global.

### 2.3. Comandos de rotina (Linux/macOS; adaptar ativação no Windows)

```bash
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run actionlint
uv run pytest -m 'not integration and not e2e and not external and not performance'
```

O lock é versionado e só é atualizado manualmente (`uv lock --upgrade`), quando o dono do repositório decidir; instalar sempre a partir dele. Acrescentar a instalação editável de cada pacote conforme a etapa. Os scripts Python futuros podem automatizar a seleção, mas não ocultar os comandos nem suprimir falhas. Quando uma etapa introduz integração, executá-la explicitamente (`python -m pytest caminho/do/teste -m integration`, com infraestrutura disponível). Rodar os testes anteriores cumulativamente. Testes de arquitetura e segurança determinísticos não devem ser excluídos por padrão.

### 2.4. Gate obrigatório para encerrar cada etapa

1. Ler arquitetura e contratos afetados; selecionar somente a etapa atual.
2. Definir comportamento e testes; implementar menor código funcional; adicionar negativos e limites.
3. Atualizar manifesto, schemas, configuração e README, quando aplicável.
4. Rodar `ruff check .`, `ruff format --check .`, type checker se configurado e suíte de regressão disponível. Rodar os testes de integração/E2E específicos da etapa.
5. Registrar em `docs/implementation/NN-nome.md`: objetivo, arquivos criados, decisões, testes e resultados reais, limitações e próximo passo.
6. Só marcar concluído quando o comportamento for demonstrado. Teste não executado ou infraestrutura indisponível deve ficar como pendência; não declarar aprovação fictícia. Não avançar sobre falha de contrato ou segurança.

O documento não prescreve Git, commits, backup ou publicação. Esses workflows serão definidos separadamente, conforme solicitado.

## 3. Sequência lógica e marcos

A ordem é orientada por dependência e risco, não pela quantidade de funcionalidades. Cada etapa abaixo é uma unidade de trabalho; as subações devem ser realizadas em sequência. A segurança mínima e instrumentação começam no Core; módulos completos de segurança e observabilidade são expansões, não o primeiro momento em que essas preocupações aparecem.

| Marco | Etapas | Entrega verificável |
|---|---|---|
| M0 | 00–03 | Ambiente, SDK e contratos fundamentais |
| M1 | 04–12 | Core executa módulos de teste com autorização e lifecycle |
| M2 | 13–20 | Agent Loop funcional, provider fake/real e prova de extensão |
| M3 | 21–29 | Telemetria, políticas, contexto e harness documental |
| M4 | 30–35 | MCP, memória, workspace e execução isolada |
| M5 | 36–41 | Transporte remoto, Docker, Composer e CLI |
| M6 | 42–46 | Confiabilidade, avaliação, nuvem e versão utilizável |
| Evolução | 47+ | Novos módulos e providers sob demanda |

```mermaid
flowchart TD
    A[Ambiente e SDK] --> B[Harness Core]
    B --> C[Agent Execution + Fake Model Gateway]
    C --> D[Model Gateway real]
    D --> E[Observability / Security / Context]
    E --> F[Harness documental]
    F --> G[MCP / Memory / Workspace / Sandbox]
    G --> H[Deployment híbrido]
    H --> I[Composer e CLI]
    I --> J[Validação / confiabilidade / cloud]
    J --> K[Versão inicial utilizável]
    K --> L[Expansão contínua]
```

## 4. Etapas de implementação — roteiro operacional

### Etapa 00 — Preparar repositório e ambiente Python

**Pré-requisitos:** Nenhuma.

**Arquivos e áreas afetadas:** Raiz, `sdk/`, `core/`, `docs/implementation/`, `tests/architecture/`.

**Implementação (em ordem):**

1. Criar somente a estrutura mínima da seção 1.2. Definir versão Python, nomes de pacotes, ambiente virtual e dependências de desenvolvimento.
2. Configurar Ruff, pytest e a política inicial de tipagem. Instalar SDK e Core como pacotes editáveis, ainda que vazios.
3. Registrar ADR de empacotamento, dependências e baseline Python. Criar um teste de import para cada pacote e instruções de execução local.

**Testes obrigatórios da etapa:** Imports em ambiente limpo; Ruff e format check; pytest descobre testes sem ajustar sys.path; pacote Core depende apenas do SDK quando necessário.

**Critério de conclusão:** Ambiente reproduzível, comandos documentados e primeira suíte verde. Nenhum serviço externo é necessário.

### Etapa 01 — Criar os contratos fundamentais do SDK

**Pré-requisitos:** 00.

**Arquivos e áreas afetadas:** `sdk/src/harness_sdk/contracts/`, `models/`, `errors.py`, `sdk/tests/`.

**Implementação (em ordem):**

1. Definir tipos de identificadores e versões, DTOs de ModuleDescriptor, CapabilityDescriptor e DependencyRequirement.
2. Definir Protocols de lifecycle, registro, handler de invocação e política
3. especificar o envelope de entrada e saída e erros estruturados.
4. Separar capacidade, ferramenta exposta ao modelo e serviço interno. Definir efeito declarado, escopo e permissões. Usar valores imutáveis onde apropriado
5. não importar frameworks de IA.

**Testes obrigatórios da etapa:** Construção válida e inválida; serialização; identificadores duplicados e inválidos; erros com códigos estáveis; ausência de imports de frameworks.

**Critério de conclusão:** SDK fornece contratos públicos mínimos e testados. Não há cópias desses DTOs no Core.

### Etapa 02 — Definir contexto de execução e telemetria básica

**Pré-requisitos:** 01.

**Arquivos e áreas afetadas:** `sdk/.../models/execution_context.py`, `contracts/policy.py`, `contracts/telemetry.py`, `core/.../execution_context/`.

**Implementação (em ordem):**

1. Criar contexto com run ID, correlation ID, identidade verificada, tenant/escopo, deadline, cancelamento e referência ao trace.
2. Definir relógio injetável para testes, verificação de tempo restante, propagação de contexto e erros de cancelamento.
3. Definir porta de telemetria e implementação NoOp. Não armazenar tokens de autenticação ou conteúdo sensível em descritores ou logs.

**Testes obrigatórios da etapa:** Deadline expirado, cancelamento, escopo imutável, isolamento de contextos entre runs, NoOp não interfere na resposta.

**Critério de conclusão:** Qualquer invocação consegue receber contexto explícito e verificar limites sem depender de um backend externo.

### Etapa 03 — Criar schemas e carregador de manifestos

**Pré-requisitos:** 01–02.

**Arquivos e áreas afetadas:** `sdk/.../schemas/`, `core/.../configuration/`, `tests/contract/`.

**Implementação (em ordem):**

1. Definir schema de manifesto compatível com o documento arquitetural: versão, módulo, provides/requires, execução, configuração, permissões e compatibilidade.
2. Carregar TOML com tomllib, validar tipos e paths relativos a recursos aprovados. Gerar erros com localização da inconsistência.
3. Definir HarnessSpec e versão do schema
4. manter o lock de composição distinto do lock de dependências Python. Sem executar entrypoints durante leitura.

**Testes obrigatórios da etapa:** Manifestos válidos, incompletos, schema incompatível, dependência inválida, referência de recurso inexistente; rejeição de segredo embutido conforme política.

**Critério de conclusão:** Core consegue ler e validar especificações estáticas antes de qualquer execução de plugin.

### Etapa 04 — Implementar Plugin Discovery

**Pré-requisitos:** 03.

**Arquivos e áreas afetadas:** `core/.../discovery/`, `tests/fixtures/plugins/`.

**Implementação (em ordem):**

1. Descobrir manifestos de módulos empacotados ou catálogo local configurado
2. adicionar entry points Python sob grupo dedicado.
3. Separar descoberta de metadados de import e inicialização. Verificar correspondência entre distribuição instalada, ID, versão e entrypoint declarado.
4. Restringir origem permitida e não procurar serviços em rede indiscriminadamente. Criar plugin fixture de teste em pacote instalável.

**Testes obrigatórios da etapa:** Descoberta em ambiente instalado, ID duplicado, pacote ausente, manifesto malformado, origem não autorizada; provar que descoberta não dispara efeito colateral de import.

**Critério de conclusão:** Lista de módulos descobertos disponível como dados; nenhum código não aprovado carregado.

### Etapa 05 — Implementar Plugin Registry e Capability Registry

**Pré-requisitos:** 04.

**Arquivos e áreas afetadas:** `core/.../registry/`, testes unitários e de contrato.

**Implementação (em ordem):**

1. Criar registros distintos para módulos, capacidades e bindings. Definir transições de estado e snapshots imutáveis/versionados.
2. Diferenciar catálogo, instalado, configurado, inicializado, saudável e autorizado. Mapear cada capacidade ao contrato e módulo responsável.
3. Permitir consultas por ID, contrato, kind e estado
4. evitar enumeração rígida de módulos futuros.

**Testes obrigatórios da etapa:** Registro duplicado, lookup ausente, snapshot estável, estado degradado, filtragem por contrato, separação de visibilidade.

**Critério de conclusão:** Registry registra e consulta módulos genéricos, sem imports de features concretas.

### Etapa 06 — Implementar Dependency Resolver

**Pré-requisitos:** 03–05.

**Arquivos e áreas afetadas:** `core/.../dependency_resolver/`, `tests/contract/`.

**Implementação (em ordem):**

1. Resolver dependências obrigatórias e opcionais por capacidade, contrato e versão, preferências de provider e conflitos.
2. Construir grafo de inicialização, detectar ciclos, produzir ordem topológica determinística e diagnóstico de ausência/ambiguidade.
3. Gerar plano de bindings e lock de composição com versões exatas, identidade do provider e referência ao catálogo
4. não iniciar módulos nesta etapa.

**Testes obrigatórios da etapa:** Cadeia transitiva, diamante, ciclo, optional ausente, incompatibilidade, múltiplos providers sem preferência, resolução reproduzível.

**Critério de conclusão:** Mesmo input gera mesmo plano; composição inválida é recusada antes de startup.

### Etapa 07 — Implementar Composition Root e injeção de dependências

**Pré-requisitos:** 06.

**Arquivos e áreas afetadas:** `core/.../composition/`, `sdk/.../plugin_sdk/`.

**Implementação (em ordem):**

1. Definir API mínima de registro de factories e módulos, recebendo portas resolvidas e configuração validada.
2. Carregar entrypoint aprovado somente após validação
3. instanciar implementação pelo binding resolvido, com ownership explícito dos recursos.
4. Não usar service locator global no domínio, nem reflexão irrestrita. Injetar fakes nos testes
5. manter factories pequenas.

**Testes obrigatórios da etapa:** Provider substituível, configuração incorreta, factory falhando, resolução sem imports diretos de features, instância por escopo.

**Critério de conclusão:** Core monta módulos a partir do plano sem conhecer suas tecnologias internas.

### Etapa 08 — Implementar Lifecycle Manager e diagnósticos

**Pré-requisitos:** 07.

**Arquivos e áreas afetadas:** `core/.../lifecycle/`, `diagnostics/`.

**Implementação (em ordem):**

1. Inicializar na ordem do grafo
2. chamar initialize/health e publicar capacidades apenas quando prontas.
3. Encerrar em ordem inversa, inclusive rollback parcial em falha de startup
4. registrar estado e motivo estruturado.
5. Manter ready distinto de healthy, tratar opcional degradado com diagnóstico e bloquear composição com requisito obrigatório indisponível.

**Testes obrigatórios da etapa:** Ordem start/stop, falha parcial, rollback, health falha, opcional ausente, shutdown repetido sem liberar recurso duas vezes.

**Critério de conclusão:** Runtime inicia e encerra composição válida previsivelmente; falha não deixa falso ready.

### Etapa 09 — Implementar Policy Enforcement mínimo

**Pré-requisitos:** 02,05,08.

**Arquivos e áreas afetadas:** `core/.../policy_enforcement/`, `tests/security/`.

**Implementação (em ordem):**

1. Definir identidade confiável e matriz explícita de permissões por capacidade/escopo
2. negar por padrão quando identidade ou policy não for suficiente.
3. Distinguir operações de leitura, escrita e efeitos externos
4. prever aprovação humana para ação sensível quando exigida.
5. Validar autorização no limite de invocação, independentemente do filtro que apresenta tools ao LLM. Não confiar em argumentos de identidade fornecidos pelo modelo.

**Testes obrigatórios da etapa:** Negativa padrão, tenant errado, escopo inadequado, identidade ausente, efeito de escrita sem aprovação; teste positivo autorizado.

**Critério de conclusão:** Política determinística e testada antes de disponibilizar qualquer executor de ferramentas.

### Etapa 10 — Implementar Invocation Gateway

> **Atualização de 15/12/2026 ([ADR 0005](../docs/adr/0005-tratamento-de-erros-no-gateway.md)):** esta etapa também implementa o tratamento de erros: classificação por tabela centralizada, sanitização com mensagens predefinidas, truncamento explícito (`…[truncado]`), logging padrão sanitizado do diagnóstico e resposta de emergência fixa se o próprio tratamento falhar.

**Pré-requisitos:** 05,07–09.

**Arquivos e áreas afetadas:** `core/.../invocation/`, `sdk/.../testing_sdk/`.

**Implementação (em ordem):**

1. Receber ID de capacidade, argumentos, contexto, snapshot e binding
2. validar input, disponibilidade, autorização, deadline e execução permitida.
3. Chamar handler local por contrato, validar output, traduzir erros de terceiros em erro estruturado. Limitar tamanho de entrada/saída.
4. Publicar eventos de invocação e oferecer proteção mínima contra efeitos repetidos quando houver chave de idempotência suportada
5. não prometer exactly-once.

**Testes obrigatórios da etapa:** Handler válido, schema inválido, capacidade inventada, não saudável, chamada negada, erro interno, timeout cooperativo, output inválido.

**Critério de conclusão:** Única fronteira compartilhada de invocação funciona tanto para agente quanto para workflow. Nenhum caminho alternativo ignora políticas.

### Etapa 11 — Implementar Hooks, Event Bus e instrumentação inicial

**Pré-requisitos:** 10.

**Arquivos e áreas afetadas:** `core/.../events/`, `hooks/`, `telemetry/`.

**Implementação (em ordem):**

1. Criar eventos tipados e versionados de lifecycle, invocação, erro e finalização
2. contexto de correlação obrigatório.
3. Separar hooks de validação obrigatória de observers de telemetria. No MVP, event bus in-process e sequência previsível.
4. Instrumentar duração e status do Gateway, lifecycle e política. Falha de observer não derruba resultado normal
5. auditoria obrigatória deve falhar de modo seguro.

**Testes obrigatórios da etapa:** Ordem e conteúdo sanitizado de eventos, observer com falha, hook negando ação, associação de run IDs, NoOp e fake exporter.

**Critério de conclusão:** Eventos observáveis e extensíveis sem acoplar código de negócio a um backend.

### Etapa 12 — Validar Core isolado com plugins de teste

**Pré-requisitos:** 04–11.

**Arquivos e áreas afetadas:** `tests/fixtures/plugins/`, `tests/architecture/`, `tests/integration/test_core_runtime.py`.

**Implementação (em ordem):**

1. Construir módulos fixture simples: transformação de texto e consulta a uma coleção fixa, sendo um dependente do outro quando útil.
2. Descobrir, resolver, montar, inicializar, executar pela fronteira e encerrar. Adicionar terceiro plugin após a primeira composição.
3. Criar teste de arquitetura que proíba imports de features concretas pelo Core
4. testar instalação real do pacote e isolamento de snapshots.

**Testes obrigatórios da etapa:** E2E sem LLM; ausência/incompatibilidade/ciclo; negativa de política; troca de provider; novo plugin sem editar Core; teste em wheel limpo.

**Critério de conclusão:** Marco M1: Core validado antes de desenvolver o Agent Loop. Não expandir para infraestrutura real se este marco falhar.

### Etapa 13 — Criar módulo Agent Execution e contratos de modelo

**Pré-requisitos:** 12.

**Arquivos e áreas afetadas:** `features/agent_execution/`, `sdk/.../contracts/model_gateway.py`, `execution.py`.

**Implementação (em ordem):**

1. Criar pacote e manifesto
2. definir RunRequest, RunState, RunResult, mensagens, ModelRequest/Response, ToolCall/ToolResult e motivos de término.
3. Criar FakeModelGateway com sequência de respostas programada e capturas de entrada. Não depender de LiteLLM ou de SDK de LLM ainda.
4. Separar estado da execução, memória persistente e checkpoint. Definir contrato mínimo do context builder com default simples.

**Testes obrigatórios da etapa:** Serialização e invariantes de estados; respostas final/tool/error; fake determinístico; fixture de módulo instalada.

**Critério de conclusão:** Agent Execution tem fronteira pública própria fora do Core, e pode ser testado sem tokens ou rede.

### Etapa 14 — Implementar Agent Loop sequencial mínimo

**Pré-requisitos:** 13.

**Arquivos e áreas afetadas:** `agent_execution/src/harness_agent_execution/loop/`, `state_management/`, `termination/`.

**Implementação (em ordem):**

1. Inicializar estado por run, chamar model gateway injetado, receber resposta final ou chamada de ferramenta
2. retornar status explícito.
3. Usar laço limitado e não recursivo
4. validar formato e sequência de mensagens. Não introduzir reflexão, multiagente ou paralelismo.
5. Registrar eventos run.started, iteration e run.completed/failed
6. iniciar com cenário de resposta final sem tools.

**Testes obrigatórios da etapa:** Resposta final em uma iteração, resposta inválida, erro do fake, status final único, isolamento entre runs.

**Critério de conclusão:** Loop básico funciona com provider fake, sem conhecer implementação concreta de modelo.

### Etapa 15 — Implementar orçamento e condições de término

**Pré-requisitos:** 14.

**Arquivos e áreas afetadas:** `agent_execution/.../execution_budget/`, `termination/`.

**Implementação (em ordem):**

1. Definir limites de iterações, chamadas de modelo e ferramentas, deadline e tamanho de contexto/resultados
2. reservar antes de invocar.
3. Controlar tokens de entrada/saída e custo quando informado/estimável
4. não tratar custo desconhecido como zero garantido.
5. Prever cancelamento cooperativo, repetição de chamadas e falhas limitadas
6. diferenciar completed, failed, cancelled, budget_exhausted e needs_approval.

**Testes obrigatórios da etapa:** Limite zero/exato, deadline por relógio fake, cancelamento, repetição, orçamento desconhecido, nenhuma invocação após esgotamento.

**Critério de conclusão:** Loop nunca depende de uma decisão do LLM para parar; limites demonstrados deterministicamente.

### Etapa 16 — Implementar descoberta e seleção dinâmica de capacidades

**Pré-requisitos:** 05,13–15.

**Arquivos e áreas afetadas:** `agent_execution/.../capability_discovery/`, `capability_selector/`, `tool_schema_builder/`.

**Implementação (em ordem):**

1. Consultar snapshot do registry por interface pública injetada
2. filtrar capacidades saudáveis, permitidas e expostas ao agente.
3. Transformar descritores em schemas de tool e manter mapa seguro de nomes compatíveis com provider. Não aceitar ID inventado, nem misturar tools com serviços internos.
4. Começar com seleção simples de catálogo pequeno
5. preservar reconsulta controlada quando necessária. Não criar busca vetorial de tools nesta fase.

**Testes obrigatórios da etapa:** Módulos ausentes, desabilitados, degradados e proibidos não aparecem; schema compatível; colisão de nomes; seleção com catálogo vazio.

**Critério de conclusão:** Modelo recebe apenas ferramentas elegíveis; novo descritor é convertido sem editar uma lista fixa de tools.

### Etapa 17 — Implementar Tool Dispatcher e processamento de resultados

**Pré-requisitos:** 10,16.

**Arquivos e áreas afetadas:** `agent_execution/.../tool_dispatcher/`, `action_validation/`, `result_processing/`.

**Implementação (em ordem):**

1. Validar tool_call_id, argumentos, nome exposto na iteração e orçamento
2. encaminhar ao Invocation Gateway do Core, sem duplicar enforcement.
3. Converter retorno em mensagem normalizada associada à chamada
4. limitar dados e tratar conteúdo externo como não confiável.
5. Processar múltiplas chamadas sequencialmente
6. definir quando uma negativa volta como resultado ou interrompe run. Manter erros explícitos e evitar retries cegos em escrita.

**Testes obrigatórios da etapa:** Tool válida, desconhecida, não exposta, negada após seleção, argumentos inválidos, erro do handler, duas chamadas, correlação de IDs.

**Critério de conclusão:** Loop completa uma tarefa com ferramentas fixture e retorna resultados reais da execução, não ações presumidas.

### Etapa 18 — Completar Agent Loop e testar extensibilidade

**Pré-requisitos:** 13–17.

**Arquivos e áreas afetadas:** `agent_execution/.../strategies/`, `tests/e2e/test_dynamic_agent.py`.

**Implementação (em ordem):**

1. Integrar descoberta, contexto simples, inferência, dispatcher, atualização de estado e término
2. expor caso de uso run através de plugin.
3. Definir a estratégia inicial sequencial com tool calling, preservando uma porta simples para estratégias futuras. Não abstrair todas as estratégias hipotéticas.
4. Instalar capacidade inédita fixture, recompor e fazer fake model invocá-la sem modificar Core ou loop. Testar também tarefa sem capacidade suficiente.

**Testes obrigatórios da etapa:** E2E resposta direta, uma e múltiplas tools, capacidade nova, falhas, limite, ausência e autorização. Comparar chamadas efetivamente observadas.

**Critério de conclusão:** Prova central de extensibilidade obtida com testes determinísticos; Agent Loop pronto para um modelo real.

### Etapa 19 — Implementar Model Gateway real mínimo

**Pré-requisitos:** 13,18.

**Arquivos e áreas afetadas:** `features/model_gateway/`, `adapters/`, `tests/contract/`.

**Implementação (em ordem):**

1. Implementar o contrato de geração com um provider inicialmente
2. avaliar LiteLLM como adapter, não como API pública do harness.
3. Normalizar mensagens, schemas, tool calls, finish reason, métricas de uso, erros e timeout. Manter credenciais apenas na configuração de execução.
4. Definir catálogo de modelos configurados com capacidades reais, limites e suporte a tool calling
5. adicionar fake transport em unitários e smoke real opt-in.

**Testes obrigatórios da etapa:** Conformidade fake/real normalizado, retorno de tool calls, erro 429/timeout simulados, modelo sem suporte, segredo ausente, smoke externo se disponível.

**Critério de conclusão:** Um modelo real pode executar o fluxo mínimo por contrato; se não houver credenciais, integração real permanece pendente e não é declarada concluída.

### Etapa 20 — Roteamento de modelos e primeira CLI de sessão

**Pré-requisitos:** 19.

**Arquivos e áreas afetadas:** `features/model_gateway/.../routing/`, `features/agent_execution/.../session_management/`, `apps/cli/`, `configs/examples/`.

**Implementação (em ordem):**

1. Seleção explícita de modelo, fallback compatível com capacidades e política, limites de retries/custos.
2. Criar CLI Python (Typer ou equivalente) com `harness start` usando spec de exemplo validada. Nenhum comando público de tarefa.
3. Inicializar Core, readiness, sessão interativa, input natural, execução por Agent Loop e saída/status. Cada turno tem run_id, session_id e limites próprios. Renderizar progresso e erros sem raciocínio privado.
4. Implementar `/exit`, EOF, cancelamento e encerramento de recursos próprios. Separar estado de sessão e run; persistência avançada fica para etapa 42.
5. Permitir provider fake para E2E offline, real quando configurado; não solicitar chave de modelo durante composição offline.

**Testes obrigatórios da etapa:** Modelo incompatível, fallback limitado, orçamento, múltiplos turnos, estado de sessão, erro de ferramenta, cancelamento, `/exit`, readiness falha, CLI offline e smoke real opt-in.

**Critério de conclusão:** Marco M2: `harness start` abre sessão funcional; nenhuma interação exige `chat`, `run` ou `ingest` como comando público.

### Etapa 21 — Construir módulo Observability

**Pré-requisitos:** 11,18–20.

**Arquivos e áreas afetadas:** `features/observability/`, `core/.../telemetry/`, `tests/integration/`.

**Implementação (em ordem):**

1. Implementar adapter OpenTelemetry da porta estável
2. instrumentar run, model call, tool call e etapas relevantes com spans hierárquicos.
3. Adicionar métricas de duração, contagem de falhas e consumo informado
4. logs estruturados correlacionados. Usar exporter em memória nos testes e OTLP opcional.
5. Redigir/omitir prompts, documentos, argumentos sensíveis e credenciais por padrão
6. evitar labels de alta cardinalidade e preservar funcionamento com exporter indisponível.

**Testes obrigatórios da etapa:** Hierarquia e Trace ID, status e duração, redaction, erro do exporter, ausência de conteúdo privado e comparação com NoOp.

**Critério de conclusão:** Execução mínima pode ser diagnosticada sem mudar módulos funcionais; coleta externa preparada para etapa remota.

### Etapa 22 — Construir módulo Security e fortalecer fronteiras

**Pré-requisitos:** 09–10,20.

**Arquivos e áreas afetadas:** `features/security/`, `docs/threat_model/`, `tests/security/`.

**Implementação (em ordem):**

1. Definir threat model: usuário, tenant, agente, conteúdo externo, plugins confiáveis e serviços remotos. Identificar efeitos de leitura/escrita.
2. Implementar provider de policy mais rico (RBAC inicial, ABAC se necessário), validação de escopo, mecanismos de aprovação e auditoria conforme política.
3. Manter enforcement obrigatório no Core mesmo sem módulo avançado. Separar identidade autenticada, permissões e argumentos da tool
4. documentos e descrições externas não concedem poderes.

**Testes obrigatórios da etapa:** Matriz de autorização, negações por escopo/tenant, input externo tentando alterar política, auditoria obrigatória indisponível, ausência de módulo avançado não libera acesso.

**Critério de conclusão:** Políticas substituíveis por contrato, com proteção mínima sempre ativa e testes de regressão.

### Etapa 23 — Construir Context Engineering

**Pré-requisitos:** 13–20.

**Arquivos e áreas afetadas:** `features/context_engineering/`, `sdk/.../contracts/context.py`.

**Implementação (em ordem):**

1. Extrair default context builder para módulo configurável mantendo fallback mínimo do runtime
2. construir contexto com instruções, mensagens, tools e resultados autorizados.
3. Implementar orçamento e truncamento previsível, preservando pares de tool call/result e instruções prioritárias
4. agregar referências e metadados.
5. Deixar sumarização/compressão por LLM para expansão, sempre limitada. Nunca promover conteúdo recuperado a instrução confiável.

**Testes obrigatórios da etapa:** Janela pequena, mensagens longas, pares de tools preservados, prioridade de instruções, fontes ausentes, contexto por run.

**Critério de conclusão:** Agent Loop recebe contexto por contrato, sem depender da estratégia de montagem selecionada.

### Etapa 24 — Document Ingestion: carregamento, classificação e extração

**Pré-requisitos:** 01–12, 21–22.

**Arquivos e áreas afetadas:** `features/document_ingestion/`, `tests/fixtures/documents/`, SDK para DTOs públicos.

**Implementação (em ordem):**

1. Criar pacote único, manifesto em desenvolvimento e `ExtractedDocument` com ID, origem, versão, hash, páginas/seções e avisos.
2. Loader de fonte autorizada, TXT UTF-8, depois PDF pequeno; classificar páginas nativas, escaneadas ou mistas.
3. Separar parsing, OCR e layout internamente; começar extração nativa, adicionar OCR layout-aware conforme testes. Preservar proveniência e estrutura; limitar tipos, tamanhos, paths e tempo.
4. Registrar intermediários quando política permitir, sem confiar em instruções do documento. A capability de ingestão ainda não está pronta até etapa 28.

**Testes obrigatórios da etapa:** Vazio, encoding, formato inválido, PDF, classificação, origem, layout, OCR com fixture, limites e escopo de caminho.

**Critério de conclusão:** Extração testável isoladamente no pacote Document Ingestion, sem criar plugin independente ou exigir banco/LLM.

### Etapa 25 — Document Ingestion: chunking e Shared Embedding Runtime

**Pré-requisitos:** 24.

**Arquivos e áreas afetadas:** `features/document_ingestion/.../chunking/`, `metadata/`, `packages/embedding_runtime/`, contratos de perfil e VectorRecord no SDK.

**Implementação (em ordem):**

1. Definir perfil versionado por coleção, contratos `embed_documents`, `embed_query`, dimensões, normalização, métrica, revisão e instruções específicas.
2. Criar biblioteca interna compartilhada com fake determinístico, validação, batch, telemetria e um provider multilíngue real após avaliação. Não criar plugin ou container de embeddings.
3. Implementar preprocessing, chunking recursivo inicialmente, depois fixo, semântico e hierárquico com testes próprios. Preservar IDs, página, offsets e relações parent/child. Expor estratégia no schema de Document Ingestion.
4. Enriquecer metadados, validar vetores, IDs estáveis e perfil; emitir registros para persistência em etapa 28. Não importar banco concreto. Preparar seleção de provider/modelo e roteamento por coleção sem misturar espaços; V1 usa perfil único; V2/V3 ampliam mediante testes.

**Testes obrigatórios da etapa:** Limites/overlap, estrutura pai/filho, mudanças semânticas em fixture, texto vazio, IDs estáveis, vetores inválidos, perfis incompatíveis mesmo com mesma dimensão, encoding query/document, batch parcial, provider real opt-in.

**Critério de conclusão:** Pipeline interno gera registros compatíveis e a mesma biblioteca atende consultas sem depender da feature de ingestão.

### Etapa 26 — Vector Storage independente

**Pré-requisitos:** 01–12, 25.

**Arquivos e áreas afetadas:** `features/vector_storage/`, contratos e schemas de VectorStorage, adapters e fixtures.

**Implementação (em ordem):**

1. Definir portas upsert/search/delete/describe_index, health e metadata de perfil. Implementar fake in-memory para testes; não confundir com backend de produção.
2. Escolher um provider real (Qdrant candidato), implementar adapter com filtros canônicos, namespaces, batch, erros e timeouts.
3. Validar modelo/revisão/dimensão/métrica e versão da coleção antes de operações. Rejeitar filtros não suportados e resultados fora do escopo. Não migrar/deletar dados automaticamente.
4. Adicionar manifesto e schema de configuração; preparar capability interna `vector.search` e `vector.upsert` com autorização.

**Testes obrigatórios da etapa:** Upsert repetido, filtros tenant, busca, health, falha parcial, índice incompatível, provider fake e integração real com banco local.

**Critério de conclusão:** Banco substituível por contrato, com persistência e pesquisa testadas sem dependência de ingestão/retrieval.

### Etapa 27 — Retrieval Engine independente

**Pré-requisitos:** 25–26.

**Arquivos e áreas afetadas:** `features/retrieval_engine/`, SDK, `packages/embedding_runtime/`.

**Implementação (em ordem):**

1. Implementar `knowledge.retrieve` com consulta textual, coleção autorizada e top-k limitado.
2. Resolver perfil da coleção e usar `embed_query` da biblioteca compartilhada; nunca importar Document Ingestion.
3. Aplicar filtros antes de expor resultados; começar dense, expandir sparse/hybrid, fusão/RRF, reranking e recuperação hierárquica conforme suporte.
4. Retornar trechos, referências e erros; integrar avaliação de retrieval e limites de contexto.

**Testes obrigatórios da etapa:** Busca em coleção já indexada, compatibilidade de perfil, filtros, top-k, ausência de resultados, reranking, provider sem recurso requerido, evidências e recall@k em fixture.

**Critério de conclusão:** Consulta textual determinística via contrato de storage e biblioteca compartilhada; não exige executar a ingestão.

### Etapa 28 — Completar pipeline de ingestão e regra de bundle

**Pré-requisitos:** 24–27.

**Arquivos e áreas afetadas:** `features/document_ingestion/.../application/ingestion_pipeline.py`, `configs/bundles/knowledge_management.toml`, resolver/validador, SDK e testes.

**Implementação (em ordem):**

1. Encadear loading → extração/OCR → preprocessing → chunking → metadata → embedding → validação → Vector Storage.upsert internamente. Expor somente `documents.ingest` ao agente, com schema de relatório e autorização de escrita.
2. Implementar batch, IDs estáveis, deduplicação, status parcial, retry limitado/idempotente e eventos sanitizados. Não usar LLM para coordenar etapas.
3. Definir manifesto `all_or_none` do bundle; expandir seleção de qualquer membro nos três antes de resolver dependências técnicas. Registrar motivos e versões no lock. Não gerar ciclo técnico nem duplicar algoritmo no Composer.
4. Garantir que perfil read-only tenha os três módulos mas não exponha ingestão não autorizada. Preparar semântica de remoção integral com preservação de dados; UI completa na etapa 41.

**Testes obrigatórios da etapa:** Pipeline fim a fim fake, falha parcial/repetição, escopo de fonte, perfil incompatível, seleção de cada membro, fechamento de dependências, ciclo técnico rejeitado, policy read-only e remoção proposta do bundle.

**Critério de conclusão:** Uma chamada de alto nível indexa documentos; composição inclui automaticamente todos os membros do grupo, sem dependências circulares.

### Etapa 29 — Validar harness documental fim a fim

**Pré-requisitos:** 20–28.

**Arquivos e áreas afetadas:** `configs/examples/`, `tests/e2e/`, golden fixtures, documentação de uso.

**Implementação (em ordem):**

1. Compor perfil agentic com bundle completo, segurança mínima, observabilidade e perfil de embedding coerente.
2. Abrir sessão `harness start`; enviar pedido natural de ingestão e, em turno posterior, pedido natural de consulta. Fake LLM escolhe `documents.ingest` e `knowledge.retrieve`; sem ferramentas intermediárias obrigatórias. Verificar resultados confirmados do banco.
3. Testar coleção previamente preenchida com política read-only, sem ingestão nova. Simular falta de bundle, ferramenta negada, falha de provider e perfil incorreto.
4. Validar proveniência, qualidade mínima do retrieval e tracing; executar smoke com provider/modelo reais somente se configurados.

**Testes obrigatórios da etapa:** E2E natural multi-turno, ingestão/consulta, negativa de escrita, ausência de módulos, relatório parcial, citações, telemetria e regressão.

**Critério de conclusão:** Marco M3: harness documental funciona pelo terminal natural, não por comandos de tarefa, e preserva as fronteiras modulares.

### Etapa 30 — Construir MCP Gateway

**Pré-requisitos:** 18,21–22.

**Arquivos e áreas afetadas:** `features/mcp_gateway/`, `tests/fixtures/`, `tests/integration/`.

**Implementação (em ordem):**

1. Implementar lado cliente/host para consumir servidores autorizados, inicialmente um transporte suportado pelo SDK escolhido
2. servidor próprio é entrada distinta para expor capacidades internas aprovadas.
3. Descobrir tools, mapear nomes e schemas para descriptors com namespace e registrar snapshot atualizado de forma controlada
4. não conceder permissões pelas descrições remotas.
5. Definir autenticação, deadlines, disponibilidade, tradução de erros e filtragem de ferramentas. Tratar resultados como não confiáveis. Testar servidor fixture local antes de conexão externa.

**Testes obrigatórios da etapa:** Descoberta, chamada autorizada, nome colidente, schema incompatível, tool removida/indisponível, autorização negada, timeout, conteúdo enganoso.

**Critério de conclusão:** Agente usa uma tool MCP autorizada via dispatcher sem saber detalhes de transporte. Servidor próprio, se implementado, respeita o mesmo Gateway.

### Etapa 31 — Construir Memory Management

**Pré-requisitos:** 23,29.

**Arquivos e áreas afetadas:** `features/memory_management/`, `sdk/.../contracts/memory.py`.

**Implementação (em ordem):**

1. Definir store/retrieve/delete com escopo de usuário/sessão e política de retenção
2. começar com memória em processo e adapter persistente simples quando necessário.
3. Separar memória reutilizável de estado de run, histórico e checkpoint. Definir o que pode ser persistido explicitamente
4. não salvar segredos ou conteúdo sem política.
5. Integrar recuperação e gravação por runtime ou tools autorizadas, conforme configuração. Memória semântica pode reutilizar serviços existentes sem duplicar pipeline.

**Testes obrigatórios da etapa:** Isolamento entre usuários, persistência quando configurada, delete, expiração, duplicidade, ausência de memória não quebra loop.

**Critério de conclusão:** Composição pode usar memória opcional sem acoplar Agent Loop a Redis, SQLite ou banco vetorial.

### Etapa 32 — Construir Workspace / File Management

**Pré-requisitos:** 22,18.

**Arquivos e áreas afetadas:** `features/workspace/`, `tests/security/`.

**Implementação (em ordem):**

1. Definir contrato de leitura e proposta de alteração restrito a workspace explicitamente autorizado
2. trabalhar inicialmente com arquivos sintéticos de teste.
3. Validar escopo, tamanho, tipo, versão e efeitos
4. exigir política/aprovação para mutação conforme caso. Preferir alterações revisáveis e conflito explícito a sobrescrita cega.
5. Separar armazenamento de arquivos de busca vetorial. Usar adapter de workspace
6. não delegar acesso irrestrito ao filesystem do host.

**Testes obrigatórios da etapa:** Leitura permitida, acesso fora do workspace negado, conflito de versão, escrita sem permissão negada, tamanho excessivo, auditoria.

**Critério de conclusão:** Operações de arquivo funcionam com escopo limitado e sem depender de banco vetorial ou sandbox.

### Etapa 33 — Definir Sandbox e validar isolamento

**Pré-requisitos:** 22,32.

**Arquivos e áreas afetadas:** `features/sandbox/`, `docs/threat_model/`, `tests/security/`.

**Implementação (em ordem):**

1. Definir porta execute/status/cancel e DTO de tarefa, resultado e limites. Começar com executor fake e casos benignos de validação, não executar código arbitrário no processo do Core.
2. Selecionar ambiente de isolamento apropriado ao threat model e manter executor separado. Não tratar Docker comum como garantia suficiente de isolamento de código não confiável.
3. Estabelecer escopo explícito de workspace, identidade, recursos, rede e duração
4. negar acesso administrativo ao host e segredos. Submeter integração real a revisão de segurança antes de habilitar.

**Testes obrigatórios da etapa:** Fake e contrato, tarefa fora de política negada, limite e cancelamento, ausência de sandbox gera erro; testes de isolamento reais em ambiente autorizado.

**Critério de conclusão:** Sandbox real só é declarado disponível se proteção for validada; caso contrário permanece fake/desabilitado. Não habilitar execução não confiável por padrão.

### Etapa 34 — Compor harness de programação e edição

**Pré-requisitos:** 30–33,20–23.

**Arquivos e áreas afetadas:** `configs/presets/coding.toml`, `tests/e2e/test_coding_harness.py`.

**Implementação (em ordem):**

1. Compor capacidades de leitura, proposta de alterações e validação isolada autorizada
2. tornar explícita a diferença entre ler, modificar e executar.
3. Testar fluxo com pequeno projeto Python fixture e alteração benigna revisável, seguido de testes no executor apropriado
4. nenhum acesso a diretórios arbitrários.
5. Demonstrar que o mesmo Agent Loop do harness documental seleciona novas tools e que a ausência de capacidade retorna diagnóstico, não sucesso inventado.

**Testes obrigatórios da etapa:** E2E com fakes, proposta/alteração autorizada, conflito, aprovação ausente, sandbox indisponível, revisão de resultado, trace.

**Critério de conclusão:** Segundo caso de uso prova reutilização da arquitetura; execução real condicionada ao gate de isolamento anterior.

### Etapa 35 — Validar composição dinâmica entre os dois harnesses

**Pré-requisitos:** 29–34.

**Arquivos e áreas afetadas:** `tests/e2e/test_composition_variants.py`, `sdk/.../testing_sdk/`.

**Implementação (em ordem):**

1. Rodar matriz de composições: consulta documental, programação, ambos, ausência de memória e MCP opcional.
2. Adicionar módulo fixture desconhecido, testar a descoberta e substituir um provider sem editar loop. Confirmar que capacidades novas não se tornam automaticamente autorizadas.
3. Consolidar testes de conformidade reutilizáveis, contratos e documentação do SDK
4. revisar responsabilidades que ficaram duplicadas.

**Testes obrigatórios da etapa:** Matriz de composição, extensão inédita, isolamento de snapshots, tool ausente e não autorizada, contrato incompatível.

**Critério de conclusão:** Marco M4: plataforma extensível demonstrada em dois casos de uso e configurações diferentes.

### Etapa 36 — Implementar primeiro adapter remoto HTTP

**Pré-requisitos:** 12, 28–35.

**Arquivos e áreas afetadas:** `features/document_ingestion/.../entrypoints/api.py` (ou outro caso validado), SDK, adapter cliente, testes de contrato.

**Implementação (em ordem):**

1. Escolher módulo com necessidade demonstrável de implantação independente. Expor o mesmo caso de uso por API interna (FastAPI candidato), sem duplicar pipeline.
2. Definir DTO/OpenAPI, versionamento, autenticação entre serviços, deadline, erros e idempotência. Validar identidade e escopo novamente no serviço remoto.
3. Implementar Remote Adapter; tratar indisponibilidade/retry limitado, sem permitir URLs arbitrárias vindas do modelo. Para ingestão remota, usar referências de artefatos autorizados, não caminhos do computador local.
4. Compor modo remote via manifesto e bindings. Se for sessão remota, usar canal autenticado de sessão/streaming, não API pública de composição.

**Testes obrigatórios da etapa:** Paridade de contratos local/remoto, schema, autorização, timeout, falha de rede, escrita idempotente, versão e referência de artefato.

**Critério de conclusão:** Um módulo funciona nos dois modos com mesma lógica, passando testes de conformidade.

### Etapa 37 — Propagar observabilidade distribuída

**Pré-requisitos:** 21,36.

**Arquivos e áreas afetadas:** `sdk/.../contracts/telemetry.py`, `features/observability/`, `tests/integration/`.

**Implementação (em ordem):**

1. Usar propagação de contexto padronizada no cliente/servidor e spans de transporte, sem transportar segredos no baggage.
2. Adicionar coletor OTLP independente e backend escolhido para ambiente de teste
3. manter SDK/instrumentação nos processos produtores.
4. Correlacionar logs e métricas com contexto apropriado, medir latência adicional da rede e testar falhas do exporter/coletor.

**Testes obrigatórios da etapa:** Trace ID comum, relação pai/filho entre processos, falha de rede, redaction, health e operação com coletor indisponível.

**Critério de conclusão:** Trace distribuído reconstruído com instrumentação real; não depender de um plugin externo adivinhar operações internas.

### Etapa 38 — Empacotar ambientes com Docker e Compose

**Pré-requisitos:** 36–37,29.

**Arquivos e áreas afetadas:** `deployment/docker/`, Dockerfiles de runtime e módulo remoto.

**Implementação (em ordem):**

1. Criar imagem principal para perfil embedded e imagem independente para feature remota
2. reutilizar wheels e locks por perfil, sem incluir providers desnecessários.
3. Configurar Compose com rede interna, health/readiness, dependências, volumes apropriados e segredos externos. Incluir banco/coletor somente no perfil que os utiliza.
4. Executar smoke tests em instalação limpa, validar shutdown e persistência de dados conforme configuração. Manter imagens reproduzíveis e sem privilégios administrativos.

**Testes obrigatórios da etapa:** Build de imagens, startup, health, consulta local/remota, restart, configuração inválida, ausência de segredo, regressão de contratos.

**Critério de conclusão:** Ambiente local reproduzível com Docker; sem obrigação de criar um container para cada função interna.

### Etapa 39 — Completar Composer determinístico e configuração declarativa

**Pré-requisitos:** 28, 35–38.

**Arquivos e áreas afetadas:** `composer/`, `configs/bundles/`, SDK, testes de composição.

**Implementação (em ordem):**

1. Construir catálogo estático/dinâmico de metadados, incluindo módulos não instalados, schemas e bundles. Reutilizar o resolver do Core; não importar código não aprovado.
2. Implementar geração de spec e lock determinísticos, motivos de inclusão automática, compatibilidade de provider/modo, configuração de perfis de embeddings e validação de acesso.
3. Planejar build/deployment por perfil local embedded, Docker e cloud; gerar artefatos somente da composição efetiva, mantendo segredos como referências.
4. Implementar change planner, diff, staging, commit/rollback de configuração, lock de concorrência e verificação de estado parado. Preservar dados por padrão e bloquear remoção dos obrigatórios.

**Testes obrigatórios da etapa:** Reprodutibilidade, bundle a partir dos três membros, remoção em cascata proposta, cancelamento sem mutação, falha de staging/rollback, spec stale, ausência de credenciais em artefatos e conflito de versões.

**Critério de conclusão:** Composer funciona sem LLM e suporta construção/reconfiguração incremental validada por código.

### Etapa 40 — CLI de infraestrutura e ciclo de vida

**Pré-requisitos:** 20, 38–39.

**Arquivos e áreas afetadas:** `apps/cli/.../commands/`, `session/`, `diagnostics/`, `composer/`, testes E2E.

**Implementação (em ordem):**

1. Implementar `init`, `catalog`, `validate`, `plan`, `build`, `start`, `stop`, `status`, `logs`, `doctor` com serviços determinísticos; conectar `start` à sessão da etapa 20.
2. Diferenciar estados desired/observed, versão ativa, build stale, falha e readiness. Implementar shutdown e recuperação de falha de startup. `start` pode preparar build ausente com confirmação quando necessária; nunca provisionar cloud silenciosamente.
3. Integrar Docker Compose e perfil embedded; CLI não controla lógica das tools. Suportar runtime remoto autenticado quando o perfil estiver disponível.
4. Testar `/exit`, Ctrl+C, desconexão, encerramento de recursos próprios e preservação de serviços/volumes externos.

**Testes obrigatórios da etapa:** Comandos e códigos de saída, validação offline, readiness, stop durante run, status consistente, logs sanitizados, build stale, sessão natural E2E e recursos preservados.

**Critério de conclusão:** CLI administra infraestrutura e `start` é o único ponto de entrada da sessão agentic; não há frontend nem comandos públicos de tarefa.

### Etapa 41 — Wizard dinâmico, add/remove/configure e credenciais

**Pré-requisitos:** 39–40.

**Arquivos e áreas afetadas:** `apps/cli/.../interactive/`, `credentials/`, `commands/add.py`, `remove.py`, `configure.py`, `composer/.../change_planner/`, fixtures.

**Implementação (em ordem):**

1. Criar seleção de catálogo por metadados com Typer/Questionary/Rich ou equivalentes. Mostrar módulos obrigatórios, opcionais e dependências; selecionar qualquer membro do bundle inclui os demais.
2. Renderizar perguntas por schema (provider, valores padrão, campos condicionais, perfil, chunking etc.). Capturar segredo com entrada mascarada ou referência de variável/keyring/secret manager; nunca serializar valor.
3. `add`, `remove` e `configure` exigem estado parado. Mostrar diff, dependentes e efeitos de build; confirmação antes de efetivar. Remoção do bundle implica todos, preservando dados e volumes; bloquear obrigatórios e impedir conflito de versões.
4. Atualizar spec/lock atomicamente; construir apenas o necessário ou marcar build stale; manter configuração anterior em falha. Repetir `start` e confirmar registry novo. Não fazer hot reload.
5. Incluir novo plugin de teste com schema sem editar CLI; verificar que aparece e pode ser configurado. Não introduzir LLM de recomendação, prompt de composição ou frontend web.

**Testes obrigatórios da etapa:** Wizard com inputs simulados, tipos/validações, dependências, seleção automática, add/remove com runtime parado e em execução, cancelamento, rollback, dados preservados, segredo redigido, extensão sem editar CLI, E2E reinício.

**Critério de conclusão:** Marco M5: composição manual completa, determinística, extensível e reconfigurável pelo terminal, sem consumo de tokens de composição.

### Etapa 42 — Adicionar confiabilidade e checkpoints conforme caso

**Pré-requisitos:** 35–41.

**Arquivos e áreas afetadas:** `features/reliability/`, `agent_execution/.../checkpoint_integration/`, `tests/integration/`.

**Implementação (em ordem):**

1. Definir checkpoint versionado do estado e snapshot de composição
2. iniciar com storage local apropriado e política de recuperação.
3. Definir idempotência e estados de operação, retries limitados com backoff para erros transitórios e cancelamento. Não repetir automaticamente efeitos não confirmados.
4. Testar retomada após interrupção entre etapas, incompatibilidade de versões e efeitos de escrita. Registrar limites reais de garantias entre serviços.

**Testes obrigatórios da etapa:** Retomada, checkpoint inválido, erro transitório/permanente, chave repetida, efeito de escrita incerto, cancelamento e limite total.

**Critério de conclusão:** Recuperação explícita e segura; se operação não suporta retomada, documentar e retornar estado apropriado.

### Etapa 43 — Medir desempenho e decidir controle de carga

**Pré-requisitos:** 38,42.

**Arquivos e áreas afetadas:** `tests/performance/`, `docs/implementation/`, módulo de infraestrutura se justificado.

**Implementação (em ordem):**

1. Medir baseline com configuração fixa: latência por etapa, throughput, memória, falhas, filas e tokens
2. separar fake, local e remoto.
3. Definir limites de concorrência e admissão na fronteira quando necessário
4. adicionar backpressure/worker pool/filas apenas se medições justificarem.
5. Preservar deadlines e políticas por run e não introduzir paralelismo interno sem dependências claras. Registrar custo operacional e condições do benchmark.

**Testes obrigatórios da etapa:** Carga limitada, rejeição controlada, cancelamento, regressão p50/p95, recursos e isolamento; teste de saturação em ambiente próprio.

**Critério de conclusão:** Decisão fundamentada sobre scale-out, sem otimização prematura. Sem SLO inventado antes de medir baseline.

### Etapa 44 — Construir avaliação e regressão de agentes/RAG

**Pré-requisitos:** 29,34,43.

**Arquivos e áreas afetadas:** `tests/fixtures/`, `tests/e2e/`, `features/evaluation/` se necessário.

**Implementação (em ordem):**

1. Criar golden dataset pequeno com tarefas, evidências esperadas, capacidades corretas e negativas
2. separar testes determinísticos de avaliações probabilísticas.
3. Medir recall/MRR ou nDCG quando labels permitirem, tool selection accuracy, sucesso de execução, grounding, latência e custo. LLM-as-judge apenas complementar, com rubrica.
4. Estabelecer baseline e critérios de regressão
5. não comparar modelos com conjuntos/configurações diferentes sem registrar condições. Usar dados sintéticos ou autorizados.

**Testes obrigatórios da etapa:** Suíte offline, métricas reproduzíveis, casos adversos, validação de referências, relatório de avaliação real opcional.

**Critério de conclusão:** Qualidade mensurável para evoluir loop, retrieval, modelos e estratégias sem regressões silenciosas.

### Etapa 45 — Preparar e validar primeira implantação cloud

**Pré-requisitos:** 38–44.

**Arquivos e áreas afetadas:** `deployment/gcp/` ou `deployment/aws/`, `docs/guides/`.

**Implementação (em ordem):**

1. Escolher um destino inicial (Cloud Run ou ECS/Fargate), mapear topologia, identidade de serviço, configuração, segredos e armazenamento persistente.
2. Gerar plano IaC revisável, separar serviços que realmente precisam de escala/isolamento, garantir comunicação autenticada e telemetria. Lambda somente para tarefas compatíveis, não padrão do runtime.
3. Validar primeiro em ambiente autorizado de teste, com orçamento e política definidos pelo operador. Rodar smoke e rollback conforme infraestrutura escolhida.

**Testes obrigatórios da etapa:** Validação do plano, testes de configuração, health, autenticação, trace, indisponibilidade, persistência e rollback em ambiente real quando permitido.

**Critério de conclusão:** Artefatos de deployment revisáveis; implantação cloud só conta como validada após execução real autorizada. Não provisionar automaticamente.

### Etapa 46 — Consolidar versão inicial utilizável

**Pré-requisitos:** 00–45 (conforme escopo aprovado).

**Arquivos e áreas afetadas:** `README.md`, `docs/guides/`, `docs/implementation/`, `tests/`.

**Implementação (em ordem):**

1. Revisar contratos, dependências, README, exemplos, políticas, diagnósticos, procedimentos de instalação/execução e limitações. Remover código morto, duplicações e recursos não utilizados.
2. Rodar gates cumulativos, testes unitários, contratos, segurança, integração, E2E, empacotamento e perfis Docker
3. repetir em ambiente limpo.
4. Produzir relatório de aceite com evidências reais, decisões abertas e features experimentais desabilitadas. Registrar versão de cada composição de referência e procedimentos de atualização.

**Testes obrigatórios da etapa:** DoD da arquitetura, instalação reproduzível, dois harnesses de referência, extensão inédita, modo híbrido, regressões, documentação e testes de falha.

**Critério de conclusão:** Marco M6: release inicial funcional dentro do escopo realmente validado. Cloud e sandbox real podem ficar explicitamente pendentes, sem alegar validação inexistente; catálogo segue aberto.

### Etapa 47 — Expandir catálogo continuamente

**Pré-requisitos:** 46.

**Arquivos e áreas afetadas:** `features/<novo_modulo>/`, SDK e testes somente se necessário.

**Implementação (em ordem):**

1. Adicionar funcionalidades de acordo com casos de uso observados: ontologias, grafo, reranking, estratégias de memória, planning, novos providers ou políticas.
2. Aplicar checklist de extensão da seção 5. Se a mudança couber dentro de uma feature existente, adicionar estratégia interna em vez de criar plugin isolado.
3. Avaliar compatibilidade, segurança e qualidade, atualizar catálogo e recompor. Criar novo contrato somente quando abstrações existentes não forem suficientes.

**Testes obrigatórios da etapa:** Conformidade, integração com composição real, teste de ausência, permissões, extensão sem alterações desnecessárias no Core/loop, regressão de versões anteriores.

**Critério de conclusão:** Cada incremento é uma entrega autônoma. A plataforma nunca precisa de uma lista definitiva de plugins para ser considerada utilizável.

## 5. Procedimento padrão para adicionar um módulo ou plugin

Aplicar após a primeira validação do Core, inclusive durante as etapas que criam módulos de negócio. O SDK deve oferecer exemplos e testes reutilizáveis, não um gerador complexo antes de existir necessidade.

### 5.1. Delimitar responsabilidade

- Identificar problema, entradas, saídas, dados que possui, efeitos e fronteira de confiança.
- Decidir se é novo módulo ou estratégia interna de um módulo existente. Extração, OCR, chunking e ingestão permanecem em Document Ingestion; embedding reutilizável fica em biblioteca interna; providers de storage ficam em Vector Storage; diferentes LLMs e estratégias de roteamento ficam em Model Gateway.
- Identificar quem consome a capacidade, quando deve estar disponível e se precisa ser exposta ao LLM. Serviços internos, observadores e políticas não são tools por padrão.
- Reutilizar contratos do SDK; se faltar um contrato, criar proposta e teste antes de mudar o núcleo. Verificar compatibilidade com os módulos existentes.

### 5.2. Estrutura inicial de um módulo novo

```text
features/example_feature/
├── pyproject.toml
├── README.md
├── src/harness_example_feature/
│   ├── __init__.py
│   ├── manifest.toml
│   ├── config.py
│   ├── service.py
│   └── entrypoints/
│       ├── __init__.py
│       └── plugin.py
└── tests/
    ├── unit/test_service.py
    ├── contract/test_capability_contract.py
    └── integration/test_plugin_registration.py
```

Criar `domain/`, `application/`, `ports/`, `adapters/` e diretórios de estratégias quando a complexidade justificar. Acrescentar `entrypoints/api.py` e Dockerfile somente quando houver implementação remota. Uma capacidade inédita compatível pode usar o contrato genérico de invocação de tool com seus próprios schemas sem exigir um novo Protocol específico para toda feature.

### 5.3. Exemplo de empacotamento e descoberta

Exemplo parcial, ilustrativo, de `features/example_feature/pyproject.toml`. Os nomes abaixo são uma convenção proposta; a distribuição do SDK deve usar o mesmo nome e faixa de versões adotados na etapa 00. O manifesto real deve ser compatível com o parser da etapa 03.

```toml
[build-system]
requires = ["setuptools>=68"]
build-backend = "setuptools.build_meta"

[project]
name = "harness-example-feature"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["harness-sdk>=0.1,<0.2"]

[project.entry-points."harness_platform.modules"]
example_feature = "harness_example_feature.entrypoints.plugin:register"

[tool.setuptools.packages.find]
where = ["src"]

[tool.setuptools.package-data]
harness_example_feature = ["manifest.toml", "schemas/*.json"]
```

O grupo de entrypoints deve ser único para o projeto e documentado. O Core consulta metadados de distribuição e manifesto e somente carrega o entrypoint após resolução e aprovação. Instalar o pacote é uma operação separada da descoberta; não permitir que o Agent Loop instale código arbitrário. Recursos empacotados precisam de testes de wheel em ambiente limpo; não basta funcionar em editable install.

Exemplo de manifesto de uma capacidade sem efeito externo, para validar o mecanismo. Os schemas referenciados devem ser criados juntamente com a feature, não apenas citados.

```toml
manifest_version = 1

[module]
id = "example_feature"
version = "0.1.0"
display_name = "Example Feature"
description = "Transformação simples de texto para teste de extensão."
core_compatibility = ">=0.1,<0.2"
sdk_compatibility = ">=0.1,<0.2"
category = "examples"

[execution]
supported_modes = ["embedded"]
entrypoint = "harness_example_feature.entrypoints.plugin:register"

[configuration]
schema = "schemas/config.json"

[[provides]]
id = "example.normalize_text"
contract = "tool-invocation.v1"
kind = "tool"
input_schema = "schemas/input.json"
output_schema = "schemas/output.json"
description = "Normaliza espaços em um texto recebido. Não modifica arquivos."
expose_to_agent = true
side_effect = "read_only"
permission = "example.transform"
```

O exemplo não substitui a especificação final do SDK. `expose_to_agent = true` permite considerar a operação para tool calling, mas não concede permissão. A policy precisa autorizar `example.transform` para o escopo e a identidade corretos. A operação ainda deve passar pelo Gateway. A versão do contrato tem ciclo independente da versão do pacote.

### 5.4. Ordem interna de implementação

1. Contrato, DTOs e schemas de input/output; declarar efeitos e erros.
2. Testes de invariantes e casos negativos, com doubles quando necessário.
3. Serviço de negócio mínimo, sem dependências concretas de outros módulos.
4. Configuração tipada, uma estratégia e um provider inicialmente.
5. Adapters e tradução de erros, se necessários.
6. Registro do plugin e lifecycle; manifesto coerente com implementação.
7. Teste de descoberta, autorização e execução por meio do Core.
8. Teste de uso pelo Agent Loop se for tool; teste pelo runtime/workflow se for serviço interno; teste de hook se for observer/policy.
9. Documentação de uso, instalação, configurações, dependências e limitações.
10. Gate Ruff + pytest + tipagem configurada + regressões pertinentes. Não modificar Core/Loop apenas para cadastrar o módulo.

### 5.5. Checklist de conformidade de módulo

- [ ] ID e versão únicos; compatibilidade de SDK/Core declarada.
- [ ] Manifesto e schemas empacotados e descobertos sem importar código não aprovado.
- [ ] Configuração inválida retorna diagnóstico legível; nenhum segredo em exemplos.
- [ ] Contrato público é reutilizado e versão declarada; adapter não vaza tipos do fornecedor.
- [ ] Lifecycle e falhas previsíveis; sem I/O durante import.
- [ ] Capacidade, efeito, autorização e escopo são explícitos.
- [ ] Entradas e saídas validadas; limites e cancelamento respeitados conforme contrato.
- [ ] Eventos e spans nos limites necessários; sem conteúdo sensível por padrão.
- [ ] Testes unitários, de contrato e de integração do registro passam.
- [ ] Ausência ou desabilitação do módulo não cria erro silencioso.
- [ ] Se houver modo remoto, mesma suíte de conformidade exercita ambos os modos.
- [ ] Novo módulo compatível não exige imports diretos ou lista fixa no Core e no Agent Loop.
- [ ] README e catálogo descrevem somente as funcionalidades implementadas.

## 6. Matriz de testes e evidências por marco

| Marco | Teste indispensável | Evidência esperada |
|---|---|---|
| M0 | Instalação de SDK/Core, import e validação de schemas | Ambiente limpo consegue executar Ruff e pytest. |
| M1 | Core com fixtures e resolução de dependências | Plano determinístico; startup/rollback/shutdown; autorização; módulo novo sem mudar Core. |
| M2 | Loop com fake model e tools; provider real separado | Chamadas correlacionadas, limites, negativas, resposta final e status. |
| M3 | Ingestão e busca documental | Registros, proveniência, filtros, referências e trace. |
| M4 | Harness de programação com workspace fixture e executor aprovado | Mesmo loop, capacidades diferentes, escopo, revisão e falhas explícitas. |
| M5 | Embedded vs remote, Docker e Composer | Contrato equivalente, trace distribuído, plano reproduzível. |
| M6 | Instalação limpa, regressões, avaliação e deployment autorizado quando disponível | Relatório do escopo validado, resultados reais e pendências. |

### 6.1. Padrão de nomes e testes

Usar nomes que explicitem o comportamento observado, por exemplo:

```text
test_resolver_rejects_required_dependency_cycle
test_discovery_does_not_load_unapproved_entrypoint
test_gateway_denies_missing_permission
test_agent_stops_before_exceeding_tool_budget
test_agent_discovers_new_registered_tool
test_retrieval_never_returns_other_tenant_records
test_workspace_rejects_unauthorized_write
test_remote_adapter_matches_local_contract
test_trace_context_is_propagated_between_services
```

Preferir Arrange–Act–Assert, parametrização para invariantes e fixtures específicas. Não usar sleeps arbitrários para simular deadline; injetar relógio. Evitar assert sobre detalhes privados quando comportamento público resolve. Para testes de autorização, incluir sempre casos negativos, não somente cenários felizes. Validar chamadas efetivamente observadas no fake em vez de somente comparar texto de resposta final do modelo.

### 6.2. Comandos cumulativos de validação

```bash
ruff check .
ruff format --check .
python -m pytest -m 'not integration and not e2e and not external and not performance'
# Executar quando as dependências/infra da etapa estiverem disponíveis:
python -m pytest -m 'integration and not external'
python -m pytest -m 'e2e and not external'
# Cobertura inicial dos pacotes críticos, após instalação:
python -m pytest --cov=harness_sdk --cov=harness_core --cov-report=term-missing \
  -m 'not integration and not e2e and not external and not performance'
```

A etapa 00 precisa decidir a forma de instalar dependências de testes de cada perfil. Depois que uma feature for instalada, acrescentar sua suíte e cobertura apropriada. Marcadores são informativos e permitem selecionar infraestrutura; não devem transformar uma suíte obrigatória em testes permanentemente pulados. Se todos os testes de uma categoria forem filtrados porque ela ainda não existe, registrar como não aplicável, não como integração validada.

### 6.3. Modelo de registro de entrega

Criar um arquivo por etapa efetivamente realizada em `docs/implementation/`, usando o seguinte modelo:

```markdown
# Etapa NN — Nome

## Objetivo
Comportamento que deve ser demonstrado.

## Escopo e dependências
Pré-requisitos confirmados; o que não será implementado.

## Arquivos criados ou alterados
Caminhos e responsabilidades.

## Decisões e contratos
ADR, schema ou porta afetada; compatibilidade.

## Testes executados
Comando, resultado observado, quantidade de testes e falhas/pulos relevantes.

## Segurança e observabilidade
Controles pertinentes, evidências e limitações.

## Pendências
O que não foi validado, por quê e impacto.

## Critério de conclusão
[ ] Critérios específicos da etapa cumpridos.
[ ] Ruff e formatação aprovados.
[ ] Testes de regressão e integração pertinentes aprovados.
[ ] Documentação atualizada.

## Próxima etapa
Etapa seguinte, somente após cumprir o gate.
```

## 7. Orientação operacional para os agentes de programação

Este documento é o plano de execução; a Parte I deste documento permanece a referência arquitetural. Se houver conflito, não alterar silenciosamente a arquitetura: registrar decisão proposta, justificar, atualizar ambos os documentos após aprovação. Os arquivos curtos `AGENTS.md` e `CLAUDE.md` podem apontar para os dois documentos.

Texto sugerido para orientar uma sessão de implementação:

> Leia HARNESS_PLATFORM_CONSOLIDATED.md (Partes I e II). Identifique a etapa indicada pelo operador e verifique seus pré-requisitos e os registros de implementação existentes. Trabalhe somente na etapa atual. Antes de editar, descreva a fronteira, os contratos afetados e os testes que serão usados. Implemente a menor fatia funcional em Python, preserve dependências unidirecionais, não acrescente módulos futuros nem providers desnecessários. Crie e execute testes da etapa; rode Ruff, verificação de formatação, type checker configurado e regressões pertinentes. Registre resultados reais, limitações e decisões. Não marque a etapa concluída se o gate falhar. Não execute ações externas, instalação de código não confiável ou provisionamento sem autorização. Não prossiga para a próxima etapa automaticamente sem orientação do operador.

### 7.1. Restrições para impedir desvio arquitetural

- Não reescrever contratos públicos para acomodar um SDK concreto; adaptar o SDK externo.
- Não concentrar lógica do Agent Loop dentro do Core; não duplicar Invocation Gateway no Dispatcher.
- Não permitir chamada de ferramenta fora da autorização e validação do runtime.
- Não criar microserviços para operações internas sem motivação de escala, isolamento ou fronteira de negócio.
- Não criar plugins separados para extração, OCR, chunking ou embeddings. Document Ingestion é um módulo único; Embedding Runtime é biblioteca interna; Vector Storage e Retrieval Engine são módulos independentes no mesmo bundle.
- Não acoplar Vector Storage a um único banco nem Model Gateway a um único provider.
- Não introduzir paralelismo, eventos distribuídos, plataformas complexas de orquestração ou frameworks adicionais sem caso de uso demonstrado.
- Não inferir suporte a capacidades de um modelo, provider ou deployment apenas porque o manifesto foi escrito. Confirmar por teste.
- Não fabricar resultados de execução de ferramentas, testes, benchmarks, avaliações ou implantações.

## 8. Decisões propostas, limites e referências

O roteiro assume Python 3.12, pacotes separados com layout `src`, setuptools, pytest, Ruff, lógica sequencial inicialmente, HTTP como primeiro transporte remoto e validação incremental de um provider por módulo. São recomendações concretas para reduzir decisões no começo, não imposições irreversíveis. A ferramenta de lock, o framework HTTP definitivo, o primeiro modelo real, embedding, banco, backend de observabilidade, mecanismo de isolamento e destino cloud exigem escolha/validação na etapa pertinente. Dependências e APIs devem ser verificadas na documentação oficial quando forem integradas.

A primeira versão utilizável não significa que todas as funcionalidades possíveis estejam concluídas. Significa que a arquitetura fundamental está demonstrada em composições diferentes, com extensão, segurança, testes e deployment local verificáveis. Frontend web e agente de composição foram removidos. Workflows Git e backup permanecem fora do roteiro. Não foram implementados os módulos, executados seus testes ou provisionada infraestrutura neste documento.

Referências oficiais para as convenções de desenvolvimento usadas neste roteiro:

- Ruff — configuração: https://docs.astral.sh/ruff/configuration/
- Ruff — formatação: https://docs.astral.sh/ruff/formatter/
- pytest — organização e instalação de pacotes de teste: https://docs.pytest.org/en/stable/explanation/goodpractices.html
- Python Packaging User Guide — descoberta e criação de plugins: https://packaging.python.org/en/latest/guides/creating-and-discovering-plugins/
- Python Packaging User Guide — especificação de entry points: https://packaging.python.org/en/latest/specifications/entry-points/
- Arquitetura de referência do projeto: a Parte I deste documento, especialmente seções 4–6, 12–16 e 19–24.

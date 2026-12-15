# Auditoria da Etapa 00

Data da auditoria: 2026-12-15. Branch `ci/ingestion-golden-retrieval`, commit `fcf9fdc`, árvore de trabalho limpa.

Fontes lidas: `agent-docs/HARNESS_PLATFORM_CONSOLIDATED.md` (abreviado a seguir como CONSOL; seções 1.2, 1.3, 2, 2.1–2.4 e Etapa 00), `agent-docs/diario-de-bordo.md` (DIARIO), `agent-docs/agent_harness_ci_github_actions.md` e o código real.

## 1. Veredito geral

**A Etapa 00 está concluída quanto à estrutura e ao comportamento mínimo, com lacunas parciais.** A suíte fica verde e a estrutura mínima da seção 1.2 existe por completo. Três exigências ficam só parcialmente atendidas:

- a política de tipagem é apenas uma intenção em texto, sem verificador escolhido;
- "ambiente reproduzível" não tem lock nem versões fixadas;
- o ADR não cobre dependências.

Dois defeitos concretos também apareceram:

- `pytest` puro (sem `python -m`) falha na coleta;
- o Core importa o SDK sem declará-lo como dependência.

Pelo gate 2.4 item 6 ("só marcar concluído quando o comportamento for demonstrado"), a conclusão é defensável para o comportamento. Os pontos parciais precisam virar pendências explícitas. O próprio registro `docs/implementation/00-estrutura-minima.md:16-17` já admite lock e verificador de tipos pendentes. O DIARIO (linhas 9-21), porém, apresenta tudo como "entregue".

## 2. Verificações executadas

O `.venv` do projeto não serve para a verificação. Ele é Python 3.14.4 (`.venv/pyvenv.cfg`), não tem pytest, ruff nem os pacotes instalados, e está fora do Git. Para auditar, clonei o repositório em `<scratchpad>/clone` (commit `fcf9fdc`). Criei um venv novo com `python3.12` (3.12.16) em `<scratchpad>/venv12` e segui o README: `pip install --group dev -e ./sdk -e ./core`. Nenhum arquivo do projeto foi alterado, e as mutações abaixo foram feitas só no clone.

| Verificação | Resultado |
|---|---|
| Instalação em venv novo (`pip install --group dev -e ./sdk -e ./core`) | Sucesso. Instalou ruff 0.17.7, pytest 9.2.0, pytest-cov 7.1.0 e as duas distribuições editáveis. `pip check`: sem conflitos. |
| `python -m ruff check .` | `All checks passed!` |
| `python -m ruff format --check .` | `13 files already formatted` |
| `python -m pytest` | **8 passed** (`collected 8 items`). São 1 de import do SDK, 1 do Core, 2 de arquitetura (parametrizados) e 4 de `tests/evaluation/` (métricas de retrieval, fora da Etapa 00). |
| Contagem restrita à Etapa 00 | 4 testes, o que confere com DIARIO:61 e `00-estrutura-minima.md:13`. Os outros 4 vieram do commit `827a73e`. |
| Imports fora da raiz do repositório (`cd /tmp`) | `harness_sdk` e `harness_core` resolvem para `sdk/src/...` e `core/src/...`. A instalação editável funciona. |
| `pytest-cov` (`--cov=harness_sdk --cov=harness_core`) | 0 instruções, 100%. A cobertura é vazia por construção. |
| Descoberta sem `sys.path` | Nenhum `sys.path` nem `conftest.py` no repositório. `python -m pytest` descobre tudo. **Exceção importante na seção 3.** |

## 3. Item a item da Etapa 00

Citações vêm de CONSOL, Etapa 00 (a partir da linha ~1508) e das seções indicadas.

### 3.1 "Criar somente a estrutura mínima da seção 1.2" — **Feito, com divergências menores**

Comparação com CONSOL §1.2 (linhas 1268-1285):

| Item de §1.2 | Real | Situação |
|---|---|---|
| `HARNESS_PLATFORM_CONSOLIDATED.md` na raiz | Está em `agent-docs/` (decisão registrada em DIARIO:19 e 62) | Divergência justificada. O ADR não a registra. |
| `README.md`, `pyproject.toml`, `ruff.toml` | Presentes | OK |
| `docs/implementation/` | `00-estrutura-minima.md` | OK |
| `sdk/` com `pyproject.toml`, `src/harness_sdk/__init__.py`, `tests/test_import_sdk.py` | Presentes | OK |
| `core/` com `pyproject.toml`, `src/harness_core/__init__.py`, `tests/test_import_core.py` | Presentes | OK |
| `tests/architecture/test_dependency_direction.py` | Presente | OK (ver 3.12) |

Itens extras, nenhum previsto em §1.2:

- `LICENSE` (PolyForm Noncommercial) e `.gitignore`;
- `docs/adr/` (exigido pela Etapa 00, passo 3);
- `agent-docs/`;
- `.github/workflows/ci.yml`, `ci/`, `tests/evaluation/` e `tests/fixtures/` (commits `6411533` e `827a73e`).

Esses extras vão além do "criar somente" da etapa. A CI e os gates de retrieval/ingestão pertencem a incrementos posteriores. O DIARIO os trata como parte da entrega inicial (linhas 23-42). `.github/` e `ci/` não estão na árvore-alvo do §1.1 que consultei. A divergência é aceita pelo projeto (documento de CI), mas não está no CONSOL.

### 3.2 Versão Python — **Feito**

Exigência: "Definir versão Python" (Etapa 00) e §2: "3.12 como baseline conservadora... Usar `requires-python` nos pacotes."

Evidência:

- `requires-python = ">=3.12"` em `pyproject.toml:5`, `sdk/pyproject.toml:8` e `core/pyproject.toml:8`;
- `target-version = "py312"` em `ruff.toml:1`;
- CI com `python-version: "3.12"` em `ci.yml:31`;
- README:8 cita Python 3.12;
- ADR:5 "Python 3.12 como versão mínima".

Ressalvas:

- O ADR chama 3.12 de "versão mínima", mas CONSOL e README a tratam como baseline/referência. O limite superior não está definido.
- O `.venv` local é 3.14.4, contra a baseline 3.12. Ele não é reproduzível por esses documentos e deveria ser recriado.

### 3.3 Nomes de pacotes — **Feito**

`harness-sdk` e `harness-core` em `sdk/pyproject.toml:6` e `core/pyproject.toml:6`. Os módulos importáveis são `harness_sdk` e `harness_core`, conforme §1.2. O projeto raiz se chama `adaptive-harness` (`pyproject.toml:2`) e não é instalável (não há `[build-system]`). Isso é coerente com "projeto de desenvolvimento" (§1.1, linha do `pyproject.toml`). O ADR menciona os nomes só de forma implícita.

### 3.4 Ambiente virtual — **Parcial**

Exigência (§2): "`venv` + pip; lock gerado por ferramenta de resolução escolhida".

- O README:11-14 documenta `python3.12 -m venv .venv`, a ativação e a instalação. Eu reproduzi o procedimento com sucesso.
- O `.venv` do checkout não segue o README (3.14, vazio).
- A ferramenta de lock não foi escolhida (ver 3.5).

### 3.5 Dependências de desenvolvimento — **Parcial**

Exigência: "Definir... dependências de desenvolvimento". Em §2.3: "as versões e dependências finais devem ser resolvidas e fixadas... Após gerar o lock, instalar a partir dele".

Evidência:

- `pyproject.toml:8-9`: `[dependency-groups] dev = ["pytest>=8", "pytest-cov", "ruff"]`.
- A instalação usa `pip install --group dev` (README:14 e `ci.yml:50`). Isso exige pip com suporte a dependency groups (>= 25.1, PEP 735); o README faz `--upgrade pip` antes, então funciona.

Lacunas:

- Não há lock. `requirements/dev.in` e `dev.lock` estão no §1.1, mas não em §1.2, então não são exigidos literalmente. O §2.3 e o DIARIO tratam o lock como parte do "ambiente reproduzível". `00-estrutura-minima.md:16-17` reconhece o lock como pendente.
- `ruff` e `pytest-cov` não têm limite de versão. Hoje resolvem para ruff 0.17.7 e pytest 9.2.0, e novas versões podem mudar o resultado do lint e do format.
- O CI instala sem lock e sem fixar versões, então ele também não é reproduzível ao longo do tempo.

### 3.6 Ruff — **Feito**

Exigência: "Configurar Ruff" (§2.1: `ruff.toml` na raiz, config exemplificada).

Evidência: `ruff.toml:1-9` é idêntico ao exemplo de §2.1 (`py312`, line-length 100, `select = ["E4","E7","E9","F","I","B","UP","SIM"]`, aspas duplas, indentação por espaços). Não há configuração Ruff aninhada (os `pyproject.toml` dos pacotes não têm `[tool.ruff]`). `ruff check .` e `ruff format --check .` passam.

### 3.7 pytest — **Feito, com um defeito**

Exigência: "Configurar... pytest" (§2.2: `minversion`, `addopts = "--strict-markers --import-mode=importlib -ra"`, markers; "Instalar pacotes no ambiente em modo editável... não manipular `sys.path`").

Evidência (`pyproject.toml:11-14`):

- `minversion = "8.0"`, mesmo `addopts` e `testpaths` com diretórios existentes (a regra de §2.2 diz "adicionar somente diretórios existentes").

Divergências e defeito:

1. **Markers ausentes.** O §2.2 define `integration`, `e2e`, `external` e `performance`, e o §2.3 roda `pytest -m 'not integration and not e2e and not external and not performance'`. O `pyproject.toml` não declara markers. Com `--strict-markers`, qualquer teste futuro marcado com eles falhará até que sejam registrados. O README roda `python -m pytest` sem `-m`, e o §2.3 pede o filtro. Não afeta a suíte atual, mas é uma lacuna de configuração.
2. **Dependência implícita de `sys.path` (defeito).** `tests/evaluation/test_retrieval_metrics.py` faz `from ci.retrieval_metrics import ...`, e `ci/` não é pacote instalado nem tem `__init__.py`. Isso só resolve porque `python -m pytest` insere o diretório atual no `sys.path`. Verifiquei no clone que `pytest -q` (executável puro) falha com `ModuleNotFoundError: No module named 'ci'` na coleta, enquanto `python -m pytest` passa. Isso viola o espírito de "pytest descobre testes sem ajustar sys.path / não manipular sys.path para esconder problemas de empacotamento". O defeito vem do incremento de CI/retrieval (`827a73e`), não da Etapa 00 estrita, mas afeta o critério "primeira suíte verde" em qualquer invocação. Correção possível: `pythonpath = ["."]` ou mover `ci/retrieval_metrics.py` para um pacote instalável.
3. `testpaths` lista `tests/evaluation`, que não é da Etapa 00 (consequência da extensão da CI).

### 3.8 Política inicial de tipagem — **Parcial**

Exigência: "Configurar... a política inicial de tipagem" (§2: "mypy ou Pyright (escolher um); primeiro nos contratos... Ruff não substitui type checker"; §2.4 passo 4: "type checker se configurado").

Evidência:

- README:20-22: "A política inicial de tipagem será aplicada primeiro aos contratos quando forem introduzidos."
- ADR:14-15: "as anotações de tipos começam nos contratos públicos, com a escolha do verificador na etapa dos contratos."

A política existe só como texto e adia a escolha do verificador. Nem mypy nem Pyright estão configurados ou entre as dependências, e não há `py.typed` nem seção `[tool.mypy]`/`[tool.pyright]`. O §2.4 admite "se configurado", então o adiamento não bloqueia o gate. Ainda assim, a Etapa 00 pede "configurar" a política. É o item mais fraco, e o `00-estrutura-minima.md:16-17` o registra como pendente. Os testes existentes têm anotações (`-> None`), mas nada as verifica.

### 3.9 Instalação editável do SDK e do Core — **Feito**

Exigência: "Instalar SDK e Core como pacotes editáveis, ainda que vazios."

Evidência: `pip install -e ./sdk -e ./core` funciona em venv 3.12 novo. `pip freeze` mostra ambos como `-e`. Os imports funcionam de `/tmp`. O `.gitignore:3-4` cobre `*.egg-info/` (os diretórios `*.egg-info` presentes em `sdk/src` e `core/src` não estão versionados).

### 3.10 ADR de empacotamento, dependências e baseline Python — **Parcial**

Exigência: "Registrar ADR de empacotamento, dependências e baseline Python."

Evidência: `docs/adr/0001-empacotamento-python.md` (15 linhas) cobre:

- Python 3.12 (linha 5);
- setuptools com layout `src` e pacotes independentes (5-6);
- Ruff/pytest/dependências de desenvolvimento centralizados na raiz (6-7);
- instalação editável (7-8);
- direção das dependências (13-14);
- tipagem (14-15).

Lacunas:

- **Dependências não são decididas.** Não há registro de `pip` + `venv` versus uv, da ferramenta de lock, da política de fixação de versões, do uso de `[dependency-groups]` (e do pip mínimo) ou do backend `setuptools>=77` (presente em `sdk/pyproject.toml:2`).
- Não há seção "Contexto" nem "Alternativas".
- O título e o conteúdo falam de empacotamento e Python, mas "dependências" (do enunciado da etapa) só aparece como "dependências de desenvolvimento" na raiz.
- Não há status/data. O formato é uma "Decisão" seguida de "Consequências".
- Não registra o desvio de localização do documento mestre.

### 3.11 Teste de import por pacote — **Feito (e fraco por natureza)**

Exigência: "Criar um teste de import para cada pacote."

Evidência: `sdk/tests/test_import_sdk.py:4-5` e `core/tests/test_import_core.py:4-5` usam `import_module(...)` e verificam `__name__`. Passam.

Os testes só provam que o pacote editável é importável. Eles não distinguem instalação editável de caminho local. Isso é aceitável para a etapa, e o §2.2 já avisa que "testes de manifestos não substituem testes de instalação do wheel". Não existe teste de instalação de wheel.

### 3.12 Teste de arquitetura e "Core depende apenas do SDK" — **Parcial**

Exigência (Testes obrigatórios): "pacote Core depende apenas do SDK quando necessário". §1.3: "K --> S" (Core aponta para o SDK).

O teste (`tests/architecture/test_dependency_direction.py:9-30`) percorre, por AST, os `.py` de `sdk/src` e `core/src`. Para `import` e `from x import`, ele aceita só `harness_sdk` no SDK e `harness_core` ou `harness_sdk` no Core. A regra se aplica a qualquer raiz que comece com `harness_` ou seja `features`. Executei mutações no clone:

| Mutação em `core/src` ou `sdk/src` | Resultado |
|---|---|
| Core: `import features.foo` | Falha (detectado) |
| Core: `import harness_other` | Falha (detectado) |
| SDK: `import harness_core` | Falha (detectado) |
| Core: `import` aninhado em função | Coberto por `ast.walk` |
| Core: `import requests` (terceiro) | **Passa** (não verificado) |
| Core: `import adaptive_x` | **Passa** (nome fora do prefixo) |
| Core: `from . import x` (relativo) | Passa (correto, é interno) |
| Core: `__import__("features")` / `importlib.import_module` | Não detectado (limite de análise estática) |

Avaliação:

- O teste verifica de fato a direção SDK ← Core e a proibição de imports de `features`, o que é o núcleo da exigência.
- A proibição é por lista de prefixos conhecidos. "Depende **apenas** do SDK" não é imposto no sentido estrito: dependências de terceiros e nomes fora de `harness_*`/`features` passam.
- Não há `assert` de que existam arquivos analisados. Se `src` desaparecer, `rglob` devolve vazio e o teste passa em vazio (hoje os `__init__.py` estão vazios, então o teste passa de forma vácua até haver código).
- **Não existe checagem das dependências declaradas.** `core/pyproject.toml` não tem `dependencies = ["harness-sdk"]`, e `pip show harness-core` mostra `Requires:` vazio. Hoje o Core não importa o SDK, então nada quebra. Quando importar, `pip install ./core` sozinho produzirá um pacote quebrado, porque o SDK não é puxado. O README:20-21 e o DIARIO:16 ("poderá depender") descrevem a intenção, mas a relação não está nos metadados. Em um monorepo com dois pacotes editáveis, a lacuna fica escondida porque ambos são instalados juntos. O teste não cobre essa inconsistência entre código e metadados.
- O DIARIO:17 afirma que o teste cobre "independência do SDK em relação ao Core e do Core em relação às implementações concretas das features". Isso é verdade para `features` e `harness_*`, mas não para a dependência de terceiros.

### 3.13 Instruções de execução local — **Feito**

README:6-18 traz os comandos (venv, pip, `ruff check .`, `ruff format --check .`, `python -m pytest`). Reproduzi todos com sucesso. Diferenças em relação ao §2.3:

- o README usa `pip install --group dev` em vez de `pip install ruff pytest pytest-cov`;
- não aplica o filtro `-m 'not integration...'` (sem efeito hoje, ver 3.7);
- não cita o verificador de tipos nem o lock.

O README não avisa que `pytest` puro quebra.

### 3.14 Testes obrigatórios da etapa

| Exigência | Veredito | Evidência |
|---|---|---|
| "Imports em ambiente limpo" | **Feito** (verificado nesta auditoria) | Venv 3.12 novo no scratchpad, instalação do zero, 8 passed. Também testei `pip install ./core` isolado (importa `harness_core`). O repositório não automatiza isso: nenhum teste ou job cria um ambiente limpo. O CI, que instala do zero em runner efêmero (`ci.yml:47-50`), cumpre a função, mas o DIARIO:25 só afirma a primeira execução verde. |
| "Ruff e format check" | **Feito** | Saídas na seção 2. No CI: `ci.yml:52-56`. |
| "pytest descobre testes sem ajustar sys.path" | **Parcial** | `testpaths` + `--import-mode=importlib`, sem `sys.path` no código. Mas `pytest` puro falha por `ci` (seção 3.7, ponto 2). Só `python -m pytest` passa. |
| "pacote Core depende apenas do SDK quando necessário" | **Parcial** | Seção 3.12. |

### 3.15 Critério de conclusão — **Parcial**

Exigência: "Ambiente reproduzível, comandos documentados e primeira suíte verde. Nenhum serviço externo é necessário."

- Comandos documentados: Feito (README).
- Primeira suíte verde: Feito (8 passed, 4 da Etapa 00).
- Nenhum serviço externo: Feito. `ci/features.json` mantém docker/integration em `false`. O Gitleaks do CI é um serviço de verificação, não requisito local.
- Ambiente reproduzível: **Parcial**. Reproduzi com sucesso hoje em Python 3.12.16, mas sem lock nem versões fixadas, e com o `.venv` do checkout divergente (3.14).

### 3.16 Gate obrigatório 2.4

| Passo do gate | Veredito | Evidência |
|---|---|---|
| 1. Ler arquitetura e contratos | Feito | Não há contratos nesta etapa. A etapa foi selecionada corretamente. |
| 2. Definir comportamento e testes; negativos e limites | Parcial | Há 4 testes, e o de arquitetura tem um caminho negativo (falha ao importar proibido), verificado por mutação. Não existe teste do próprio teste. Ele passa em vácuo (3.12). |
| 3. Atualizar manifesto, schemas, configuração e README | Feito | README e configurações presentes. Manifestos e schemas não se aplicam. |
| 4. Rodar `ruff check`, `ruff format --check`, type checker "se configurado", suíte | Feito | Type checker não configurado, o que o gate admite. Integração/E2E não se aplicam. |
| 5. Registrar em `docs/implementation/NN-nome.md`: objetivo, arquivos criados, decisões, testes e resultados reais, limitações e próximo passo | **Parcial** | `00-estrutura-minima.md` (17 linhas) tem objetivo implícito, validação e próximos passos (16-17). Faltam a lista explícita de arquivos criados, a seção de decisões (só remete ao ADR) e as limitações como seção própria (só a última frase). Os resultados são genéricos ("quatro casos aprovados") e sem saída de comando. |
| 6. Só marcar concluído quando demonstrado; pendência explícita | **Parcial** | O comportamento foi demonstrado. As pendências (lock e type checker) estão em `00-estrutura-minima.md:16-17`, mas ausentes do DIARIO e do README. |

## 4. Inconsistências entre diário, README, ADR e código

1. **Número de testes.** O registro e o DIARIO (linhas 61 e 70) dizem 4 testes na Etapa 00, e a quinta entrada (linha 90) diz 8. A diferença vem de `tests/evaluation/`. O `00-estrutura-minima.md:13-14` ficou em "quatro", mas `testpaths` já inclui `tests/evaluation`. A suíte de hoje tem 8, e o registro da Etapa 00 não foi atualizado nem separa os dois conjuntos.
2. **Pendências omitidas.** O DIARIO:9-21 lista o que foi "entregue na Etapa 00" sem mencionar lock e verificador de tipos. O registro de implementação os cita como pendentes.
3. **ADR versus registro.** O registro afirma que "a decisão de empacotamento está no ADR" (linha 5-6). O ADR cobre empacotamento e Python, mas não dependências, apesar de a Etapa 00 exigir isso.
4. **DIARIO:17 versus código.** O teste de arquitetura "verifica a direção das dependências", mas não verifica terceiros, nem dependências declaradas (3.12).
5. **README:20-21 versus metadados.** "O Core poderá usar esses contratos" não se reflete em `core/pyproject.toml` (sem dependência em `harness-sdk`).
6. **DIARIO:25-26** diz que o CI roda "Ruff, compilação, pytest com cobertura e Gitleaks" em 3.12. Confere com `ci.yml:28-70`. O CI usa `python -m pytest` (`ci.yml:62`), o que esconde o defeito de `pytest` puro. O `.coverage` local não é versionado (`.gitignore:7`).
7. **Etapa 00 versus extras.** O DIARIO:44-49 coloca CI, gates e golden dataset na mesma sequência da Etapa 00, embora o roteiro "criar somente a estrutura mínima" restrinja o escopo.
8. **ADR versus localização do documento mestre.** O CONSOL §1.2 coloca `HARNESS_PLATFORM_CONSOLIDATED.md` na raiz. A decisão de manter `agent-docs/` está no DIARIO (linhas 19 e 62), mas não no ADR.

## 5. O que falta

Ordenado por importância:

1. **Escolher e configurar o verificador de tipos** (mypy ou Pyright), ou registrar a decisão de adiá-lo como pendência formal no registro da etapa e no ADR. Hoje a política é só texto.
2. **Lock e fixação de dependências** (`requirements/dev.in` + `dev.lock`, ou outra ferramenta escolhida em ADR), usados também pelo CI. Isso fecha o "ambiente reproduzível".
3. **Corrigir `pytest` puro:** a importação de `ci.retrieval_metrics` depende do diretório atual no `sys.path`. Usar `pythonpath = ["."]`, ou empacotar o módulo, ou mover o módulo.
4. **Declarar `harness-sdk` como dependência do `harness-core`** em `core/pyproject.toml` (quando o Core passar a importar o SDK) e acrescentar um teste que compare imports com as dependências declaradas.
5. **Ampliar o ADR** (ou criar o ADR 0002): ferramenta de ambiente (venv + pip versus uv), política de lock e versões, `[dependency-groups]` e pip mínimo, backend `setuptools>=77`, local do documento mestre, limite superior de Python.
6. **Registrar os markers** `integration`, `e2e`, `external` e `performance` em `pyproject.toml` (§2.2) e alinhar o README ao comando de §2.3.
7. **Endurecer o teste de arquitetura:** afirmar que há arquivos analisados, e considerar bloquear terceiros no Core e no SDK até que sejam declarados (a "allowlist" de §1.3).
8. **Completar o registro `00-estrutura-minima.md`** segundo §2.4 passo 5: arquivos criados, decisões, saídas reais dos comandos, limitações e a separação entre os 4 testes da Etapa 00 e os 4 testes de avaliação.
9. **Recriar o `.venv` local** com Python 3.12 e os comandos do README. O atual (3.14, vazio) não corresponde ao ambiente documentado.
10. Menor: documentar no README o tratamento de `agent-docs/` e a ordem do CI, e decidir se `.github/` e `ci/` entram no §1.1 do documento arquitetural.

## 6. Resolução (15/12/2026)

Os itens 1 a 9 da seção 5 foram tratados na branch `chore/etapa-00-hardening`: mypy estrito, `uv.lock` com
CI usando `uv sync --locked`, `pythonpath` para o `pytest` puro, `harness-sdk` declarado no Core, ADR 0002,
marcadores registrados, teste de arquitetura endurecido, registro da etapa completo e `.venv` recriado em 3.12
pelo uv. O item 10 (documentar `.github/` e `ci/` no roteiro) segue aberto. Veja o
[ADR 0002](../adr/0002-ambiente-uv-lock-e-tipagem.md).

### 6.1. Decisões posteriores (15/12/2026)

As pendências que dependiam de decisão foram fechadas no [ADR 0003](../adr/0003-escopo-politicas-e-qualidade.md):
`.github/` e `ci/` entram na estrutura oficial, Python 3.12 único, versões fixadas, lock manual, teste de wheel
(`tests/packaging/test_wheels.py`), cobertura mínima de 90% com testes dublados, actionlint no CI, documentação de CI
em uv, licença PolyForm Noncommercial corrigida no documento mestre e nenhuma contribuição externa. O item 10 da seção 5
está resolvido.

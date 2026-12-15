# Adaptive Harness

Monorepo Python para uma plataforma modular de execução de agentes. A Etapa 00
estabelece o empacotamento do SDK e do Core e os testes iniciais.

## Desenvolvimento local

Pré-requisito: [uv](https://docs.astral.sh/uv/). O uv baixa o Python 3.12 indicado em
`.python-version`, cria o ambiente em `.venv/` e instala SDK e Core em modo editável a
partir de `uv.lock`. Não é necessário criar ou ativar o ambiente manualmente. A partir da
raiz do repositório:

```bash
uv sync --locked        # instala exatamente o que está em uv.lock
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run actionlint
uv run pytest -m "not integration and not e2e and not external and not performance"
```

As versões das ferramentas são fixadas e só mudam manualmente (`uv lock --upgrade`, versionando o
`uv.lock`). Só o Python 3.12 é suportado. A suíte exige cobertura mínima de 90% e usa apenas testes
com dublês: nenhum teste acessa rede ou serviços externos.

O SDK (`harness_sdk`) reúne os contratos compartilhados: identificadores, versões, descritores, envelope de invocação, erros estruturados e as interfaces `Protocol` (ADR 0004). O Core depende do SDK (declarado em
`core/pyproject.toml`) e nunca o contrário. O mypy roda em modo estrito sobre `sdk/`,
`core/`, `tests/` e `ci/`. As decisões estão nos ADRs [0001](docs/adr/0001-empacotamento-python.md)
[0002](docs/adr/0002-ambiente-uv-lock-e-tipagem.md) e
[0003](docs/adr/0003-escopo-politicas-e-qualidade.md).

O [diário de bordo](agent-docs/diario-de-bordo.md) e os documentos de referência
em `agent-docs/` são versionados com o projeto.

## Contribuições

Não são aceitas contribuições externas. Veja [CONTRIBUTING.md](CONTRIBUTING.md).

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE). A licença permite usos não comerciais,
incluindo estudo pessoal e pesquisa nos termos do texto oficial. O uso comercial
fora das permissões expressas da licença exige autorização separada.

# Adaptive Harness

Monorepo Python para uma plataforma modular de execução de agentes. A Etapa 00
estabelece o empacotamento do SDK e do Core e os testes iniciais.

## Desenvolvimento local

Com Python 3.12 e Bash, a partir da raiz do repositório:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install --group dev -e ./sdk -e ./core
ruff check .
ruff format --check .
python -m pytest
```

O SDK reúne os contratos compartilhados. O Core poderá usar esses contratos
quando necessário. A política inicial de tipagem será aplicada primeiro aos
contratos quando forem introduzidos.

O [diário de bordo](agent-docs/diario-de-bordo.md) e os documentos de referência
em `agent-docs/` são versionados com o projeto.

## Licença

[PolyForm Noncommercial 1.0.0](LICENSE). A licença permite usos não comerciais,
incluindo estudo pessoal e pesquisa nos termos do texto oficial. O uso comercial
fora das permissões expressas da licença exige autorização separada.

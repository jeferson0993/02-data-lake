# Biomedical Data Lake

Catálogo + governança + visualização do Data Lake biomédico. Repositório **independente** do Projeto 1 (Coleta de Dados).

## Arquitetura

```mermaid
graph TB
    subgraph Frontend["Frontend (Vite + Plotly)"]
        D[Dashboard]
        CAT[Catálogo]
        DD[Dataset Detail]
        L[Camadas]
        B[Backup]
    end

    subgraph Gateway["API Gateway (nginx)"]
        GL[/api/lake/]
        GF[/lake/]
    end

    subgraph API["Backend (FastAPI)"]
        direction TB
        R1[catalog router]
        R2[layers router]
        R3[provenance router]
        R4[backup router]

        subgraph Services["Services Layer"]
            S1[catalog_service]
            S2[layer_service]
            S3[provenance_service]
            S4[backup_service]
            S5[minio_service]
        end

        SCH[Backup Scheduler<br/>daily 2AM / weekly Sun 3AM]
    end

    subgraph Storage["Storage"]
        PG[(PostgreSQL<br/>datasets, provenance, jobs)]
        MINIO[MinIO<br/>raw / processed / curated / archive]
    end

    subgraph Infra["Infraestrutura"]
        PROM[Prometheus<br/>/metrics]
        GH[GitHub Actions<br/>lint + test + build]
    end

    D & CAT & DD & L & B --> GF --> GL
    GL --> R1 & R2 & R3 & R4
    R1 & R2 & R3 & R4 --> S1 & S2 & S3 & S4 & S5
    S1 & S2 & S3 & S4 --> PG
    S1 & S2 & S5 --> MINIO
    SCH --> S4
    R1 & R2 & R3 & R4 --> PROM
```

## Camadas de Dados

| Camada | Bucket | Descrição | Imutável |
|--------|--------|-----------|----------|
| Raw | `raw/` | Dados originais da coleta | Sim |
| Processed | `processed/` | Dados filtrados, normalizados ou alinhados | Sim |
| Curated | `curated/` | Dados curados, anotados para consumo | Sim |
| Archive | `archive/` | Snapshots históricos para auditoria | Sim |

Promoção entre camadas sempre gera **cópia** — nenhum dado é alterado in-place.

## Estrutura do Projeto

```
02-data-lake/
├── docker-compose.yml
├── .env.example
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py               # FastAPI app
│   │   ├── config.py              # pydantic-settings
│   │   ├── database.py            # SQLAlchemy async engine
│   │   ├── models/                # Dataset, Provenance, BackupJob ORM
│   │   ├── schemas/               # Pydantic request/response
│   │   ├── api/                   # catalog, layers, provenance, backup
│   │   ├── services/              # catalog_service, layer_service,
│   │   │                          # provenance_service, backup_service,
│   │   │                          # minio_service
│   │   └── tasks/                 # backup_scheduler (cron)
│   └── tests/
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.ts
│       ├── api/client.ts          # HTTP client wrapper
│       ├── pages/                 # dashboard, catalog, dataset-detail,
│       │                          # layers, backup
│       ├── components/            # layout, sidebar, charts (Plotly), table
│       └── styles/main.css
└── scripts/
    ├── init-buckets.sh            # Cria buckets raw/processed/curated/archive
    └── seed-example.sh            # Dados de exemplo para desenvolvimento
```

## Pré-requisitos

- Docker + Docker Compose
- uv (Python) / npm (frontend)

## Setup

```bash
# 1. Configure as variáveis de ambiente
cp .env.example .env

# 2. Suba os serviços
docker compose up -d

# 3. Acesse o frontend
open http://localhost:8080
```

## API — Endpoints

### Catálogo

| Método | Caminho | Descrição |
|--------|---------|----------|
| `GET` | `/catalog` | Listar/buscar datasets (`?layer=&source=&q=&tags=&limit=&offset=`) |
| `GET` | `/catalog/{id}` | Detalhes do dataset |
| `GET` | `/catalog/{id}/files` | Listar arquivos do dataset |
| `GET` | `/catalog/{id}/download/{filename}` | Presigned URL para download |
| `GET` | `/catalog/stats` | Estatísticas (datasets por layer, tamanho por fonte) |

### Camadas

| Método | Caminho | Descrição |
|--------|---------|----------|
| `POST` | `/layers/promote` | Promover dataset (raw → processed → curated → archive) |
| `GET` | `/layers/history` | Histórico de promoções |

### Proveniência

| Método | Caminho | Descrição |
|--------|---------|----------|
| `GET` | `/provenance/{dataset_id}` | Linhagem linear de um dataset |
| `GET` | `/provenance/{dataset_id}/graph` | Grafo completo (ancestrais + descendentes) |

### Backup

| Método | Caminho | Descrição |
|--------|---------|----------|
| `POST` | `/backup/trigger` | Disparar backup manual |
| `GET` | `/backup/jobs` | Listar jobs de backup |
| `GET` | `/backup/jobs/{id}` | Detalhes de um job |

## Frontend — Páginas

| Rota | Página | Conteúdo |
|------|--------|----------|
| `/` | Dashboard | Gráficos Plotly: datasets por layer, storage por fonte, taxa de crescimento |
| `/catalog` | Catálogo | Tabela com busca/filtros, paginação, links para detalhe |
| `/catalog/{id}` | Dataset Detail | Metadados, arquivos, tags, linha do tempo de proveniência |
| `/layers` | Camadas | Cards por camada com contagem, botão de promover, histórico |
| `/backup` | Backup | Status dos jobs, botão de backup manual, histórico |

## Convenções

- Dados brutos são imutáveis — nenhuma alteração in-place. API bloqueia `DELETE` em datasets no layer `raw`.
- Promoção entre camadas sempre gera **cópia**, nunca move. Valida adjacência (raw → processed → curated → archive).
- Todo dataset possui metadados JSONB obrigatórios (`source`, `date`, `version`) — validados via Pydantic e auto-preenchidos se omitidos.
- Toda transformação registra proveniência (origem → destino) na tabela `provenance`.
- Object-lock no bucket `raw` (GOVERNANCE, 90 dias) via `init-buckets.sh`.
- Lifecycle expiry: `archive` 180d, `curated` 365d.
- Logs estruturados, nível INFO.
- Variáveis de ambiente para credenciais (nada hardcoded).
- Código em inglês, documentação em português brasileiro.

## Segurança e Qualidade

| Item | Status |
|------|--------|
| Imutabilidade raw | Bloqueado na API + object-lock no MinIO |
| Metadados obrigatórios | Validado no schema + auto-fill source/date/version |
| Services Layer | Lógica extraída para `app/services/` |
| Observabilidade | `/metrics` via prometheus-fastapi-instrumentator |
| Pre-commit | `.pre-commit-config.yaml` (ruff, mypy, trailing-whitespace) |
| CI/CD | GitHub Actions: lint + test + build |
| Testes unitários | 29 testes com mocks (pytest + httpx) |
| Testes integração | `tests/test_integration/` (requer PostgreSQL + MinIO locais) |

## Testes

```bash
# Backend — unitários
uv run pytest tests/ -v

# Backend — integração (requer PostgreSQL + MinIO em localhost)
uv run pytest tests/test_integration/ -v

# Frontend (type check + build)
cd frontend && npm run build

# Lint
uv run ruff check app/ tests/

# Type check
uv run mypy app/ tests/
```

## Stack

| Camada | Tecnologia |
|--------|-----------|
| Backend | Python 3.12+ / FastAPI |
| ORM | SQLAlchemy 2.0 (async) + Alembic |
| Validação | Pydantic v2 |
| Storage | MinIO (S3-compatible) |
| Database | PostgreSQL 16 |
| Frontend | Vanilla TypeScript, Vite, Plotly, Tailwind 4 |
| Testes | pytest + httpx + respx |
| Lint / Format | ruff |
| Type check | mypy (backend) / tsc (frontend) |
| Observabilidade | prometheus-fastapi-instrumentator |
| CI/CD | GitHub Actions |

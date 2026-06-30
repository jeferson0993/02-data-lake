# Plano de Implementação — Projeto 2: Biomedical Data Lake

## Visão Geral

Catálogo + governança + visualização do Data Lake biomédico.

Camadas de dados (`raw` → `processed` → `curated` → `archive`), API de descoberta,
front-end para navegação e backup automatizado. Repositório **independente** do Projeto 1.

---

## Escopo

| Item | Incluído |
|---|---|
| Catálogo de dados | API REST para listar, buscar e detalhar datasets |
| Camadas de dados | Mecanismo de promoção raw → processed → curated → archive |
| Proveniência | Rastreamento de linhagem (qual pipeline/etapa produziu cada dataset) |
| Backup | Automático (diário + semanal) e manual, com monitoramento |
| Front-end | Vanilla TypeScript + Vite + Plotly para navegação visual |
| Infra | Docker Compose com todos os serviços |

---

## Stack

| Área | Tecnologia |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy async, Pydantic v2 |
| Frontend | Vanilla TypeScript, Vite, Plotly |
| Storage | MinIO, PostgreSQL 16 |
| Gerenciador | uv (Python) / npm (frontend) |
| Testes | pytest + httpx + respx (backend) |
| Lint / type | ruff, mypy (backend) / tsc (frontend) |
| Migrations | Alembic |

---

## Estrutura de Diretórios

```
02-data-lake/
├── docker-compose.yml
├── .env.example
│
├── backend/
│   ├── Dockerfile
│   ├── pyproject.toml
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                # FastAPI app
│   │   ├── config.py               # pydantic-settings
│   │   ├── database.py             # SQLAlchemy async engine
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── dataset.py          # Dataset ORM
│   │   │   ├── provenance.py       # Provenance ORM
│   │   │   └── backup.py           # BackupJob ORM
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── catalog.py
│   │   │   ├── layers.py
│   │   │   ├── provenance.py
│   │   │   └── backup.py
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── catalog.py
│   │   │   ├── layers.py
│   │   │   ├── provenance.py
│   │   │   └── backup.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── catalog_service.py
│   │   │   ├── layer_service.py
│   │   │   ├── provenance_service.py
│   │   │   ├── backup_service.py
│   │   │   └── minio_service.py    # List, presigned URL, copy between layers
│   │   └── tasks/
│   │       ├── __init__.py
│   │       └── backup_scheduler.py
│   └── tests/
│       ├── __init__.py
│       ├── conftest.py
│       ├── test_api/
│       └── test_services/
│
├── frontend/
│   ├── Dockerfile
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── src/
│   │   ├── main.ts
│   │   ├── api/
│   │   │   └── client.ts          # HTTP client wrapper
│   │   ├── pages/
│   │   │   ├── dashboard.ts        # Overview com Plotly charts
│   │   │   ├── catalog.ts          # Browse/search datasets
│   │   │   ├── dataset-detail.ts   # Metadata, provenance, download
│   │   │   ├── layers.ts           # Promoção entre camadas
│   │   │   └── backup.ts           # Backup jobs
│   │   ├── components/
│   │   │   ├── layout.ts
│   │   │   ├── sidebar.ts
│   │   │   ├── charts/
│   │   │   │   ├── storage-by-source.ts
│   │   │   │   ├── datasets-per-layer.ts
│   │   │   │   └── provenance-graph.ts
│   │   │   └── table.ts
│   │   └── styles/
│   │       └── main.css
│   └── tests/
│
└── scripts/
    ├── init-buckets.sh             # Cria buckets raw, processed, curated, archive
    └── seed-example.sh             # Dados de exemplo para desenvolvimento
```

---

## Modelo de Dados

### Dataset

| Campo | Tipo | Descrição |
|---|---|---|
| id | UUID (PK) | Identificador único |
| name | str | Nome legível do dataset |
| source | enum(geo, ncbi_gene, pubmed, uniprot) | Fonte de origem |
| external_id | str | ID original na fonte |
| layer | enum(raw, processed, curated, archive) | Camada atual |
| minio_bucket | str | Bucket no MinIO |
| minio_prefix | str | Prefixo/path no bucket |
| file_count | int | Número de arquivos |
| total_size | bigint | Tamanho total em bytes |
| metadata_ | JSONB | source_version, download_date, etc. |
| tags | str[] | Tags para categorização |
| created_at | timestamptz | Data de criação no catálogo |
| updated_at | timestamptz | Última atualização |

### Provenance

| Campo | Tipo | Descrição |
|---|---|---|
| id | UUID (PK) | Identificador único |
| dataset_id | UUID (FK → Dataset) | Dataset produzido |
| source_dataset_id | UUID (FK → Dataset, nullable) | Dataset de origem (se derivado) |
| action | str | `collection`, `promotion`, `pipeline`, `manual` |
| layer_from | enum? | Camada de origem (se promotion) |
| layer_to | enum? | Camada de destino (se promotion) |
| parameters | JSONB | Parâmetros usados na transformação |
| created_at | timestamptz | Data do evento |

### BackupJob

| Campo | Tipo | Descrição |
|---|---|---|
| id | UUID (PK) | Identificador único |
| type | enum(daily, weekly, manual) | Tipo de backup |
| status | enum(pending, running, completed, failed) | Estado |
| target_path | str | Destino do backup (ex: `s3://backups/`) |
| total_size | bigint | Tamanho total |
| file_count | int | Número de arquivos |
| started_at | timestamptz | Início |
| completed_at | timestamptz, nullable | Término |
| error_message | text, nullable | Erro se falhou |

---

## Endpoints da API

### Catálogo

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/catalog` | Listar/buscar datasets (`?layer=&source=&q=&tags=&limit=&offset=`) |
| `GET` | `/catalog/{id}` | Detalhes do dataset |
| `GET` | `/catalog/{id}/files` | Listar arquivos dentro do dataset |
| `GET` | `/catalog/{id}/download/{filename}` | Redirect para presigned URL |
| `GET` | `/catalog/stats` | Estatísticas (datasets por layer, tamanho por fonte) |

### Camadas

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/layers/promote` | Promover dataset para próxima camada |
| `GET` | `/layers/history` | Histórico de promoções |

### Proveniência

| Método | Caminho | Descrição |
|---|---|---|
| `GET` | `/provenance/{dataset_id}` | Linhagem de um dataset |
| `GET` | `/provenance/{dataset_id}/graph` | Grafo completo (ancestrais + descendentes) |

### Backup

| Método | Caminho | Descrição |
|---|---|---|
| `POST` | `/backup/trigger` | Disparar backup manual |
| `GET` | `/backup/jobs` | Listar jobs de backup |
| `GET` | `/backup/jobs/{id}` | Detalhes de um job |

---

## Docker Compose

```yaml
services:
  api:           # Backend FastAPI, porta 8000
  frontend:      # Nginx servindo build estático do Vite, porta 8080
  postgres:      # postgres:16-alpine
  minio:         # minio/minio, portas 9000 e 9001
  scheduler:     # Container com cron para backup diário/semanal
  init-buckets:  # one-shot: cria buckets raw/processed/curated/archive
```

Volumes: `postgres_data`, `minio_data` (persistência).

---

## Fluxo de Promoção entre Camadas

```
POST /layers/promote { dataset_id: "...", target_layer: "processed", notes: "..." }

1. Valida se target_layer é adjacente (raw→processed, processed→curated, curated→archive)
2. Cria cópia dos dados no bucket/prefix de destino (objetos imutáveis)
3. Atualiza Dataset.layer no PostgreSQL
4. Registra Provenance (action: "promotion", layer_from, layer_to)
5. Retorna 200 OK com o dataset atualizado
```

---

## Frontend — Páginas

| Rota | Página | Conteúdo |
|---|---|---|
| `/` | Dashboard | Gráficos Plotly: datasets por layer, storage por fonte, taxa de crescimento |
| `/catalog` | Catálogo | Tabela com busca/filtros, links para detalhe |
| `/catalog/{id}` | Dataset Detail | Metadados, lista de arquivos, tags, provenance timeline |
| `/layers` | Camadas | Visão geral das camadas, botão de promover, histórico |
| `/backup` | Backup | Status dos jobs, botão de backup manual, histórico |

---

## Fases de Implementação

### Fase 1 — Fundação (dias 1-2)

- `backend/pyproject.toml` com uv, ruff, pytest, mypy
- `frontend/package.json` com Vite, TypeScript, Plotly
- `docker-compose.yml` (api, frontend, postgres, minio, scheduler, init-buckets)
- Backend: `config.py`, `database.py`, models (Dataset, Provenance, BackupJob)
- Backend: migration Alembic inicial
- Backend: `main.py` com `/health`
- Frontend: Vite scaffolding, `main.ts`, layout vazio
- `.env.example`

### Fase 2 — Catálogo (dias 3-5)

- `services/minio_service.py` — list objects, presigned URL, copy, stat
- `services/catalog_service.py` — CRUD, search, stats aggregation
- `api/catalog.py` — endpoints de listagem, detalhe, download, stats
- Testes com MinIO mock

### Fase 3 — Camadas + Proveniência (dias 6-8)

- `services/layer_service.py` — validação de adjacência, copy entre buckets
- `services/provenance_service.py` — registro e consulta de linhagem
- `api/layers.py` — promote + history
- `api/provenance.py` — lineage + graph
- Testes de promoção (raw → processed → curated → archive)

### Fase 4 — Backup (dias 9-10)

- `services/backup_service.py` — sync MinIO → destino de backup
- `api/backup.py` — trigger + job monitoring
- `tasks/backup_scheduler.py` — cron para backup diário/semanal
- Container scheduler no docker-compose

### Fase 5 — Frontend (dias 11-15)

- `api/client.ts` — wrapper HTTP tipado
- Dashboard: charts Plotly (storage-by-source, datasets-per-layer)
- Catálogo: tabela com colunas sortable, busca, paginação
- Dataset Detail: metadata, arquivos, timeline de proveniência
- Layers: cards das camadas com contagem, ação de promover
- Backup: tabela de jobs, botão trigger

### Fase 6 — Qualidade (dias 16-17)

- Ruff + mypy passando no backend
- tsc passando no frontend
- Testes de integração (compose de test)
- README.md com setup, screenshots, arquitetura
- Revisão final

---

## Convenções

- **Código**: identificadores em inglês
- **Documentação**: português brasileiro
- **Dados brutos são imutáveis**: buckets raw, processed, curated e archive são cópia, nunca alteração in-place
- **Metadados**: todo dataset registrado no PostgreSQL tem metadata_ JSONB
- **Promoção**: sempre gera cópia, nunca move (garante imutabilidade)
- **Proveniência**: toda transformação registra origem → destino
- **Logs**: estruturados (JSON), nível INFO
- **Variáveis de ambiente**: sem credenciais hardcoded
- **Seed aleatório**: fixado quando aplicável

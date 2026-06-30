---
title: "Construindo um Data Lake Biomédico com FastAPI, MinIO e PostgreSQL"
description: "Como implementar um catálogo de datasets com 4 camadas imutáveis, proveniência completa e backup automatizado para ambientes de bioinformática"
tags: [fastapi, python, postgresql, bioinformatics, devops]
published: false
---

## O Problema

Pesquisa biomédica computacional lida com dados de dezenas de fontes públicas: NCBI GEO (expressão gênica), UniProt (proteínas), PubMed (literatura), PDB (estruturas), DrugBank (fármacos), e mais. Cada uma com formato, periodicidade e qualidade diferentes.

Sem governança, o cenário típico é:

- Dados baixados "na mão" espalhados em pastas
- Ninguém sabe qual versão do dado foi usada em qual análise
- Reproductibilidade? Sorte
- Colaboração? Cada um tem sua cópia

Foi para resolver isso que construímos o **Biomedical Data Lake** — um catálogo centralizado com 4 camadas imutáveis, proveniência em grafo e backup automatizado.

---

## Arquitetura

O Data Lake organiza os dados em **4 camadas**, cada uma correspondendo a um bucket no MinIO (S3-compatible):

```
raw/        → Dados originais da coleta (imutável, object-lock 90 dias)
processed/  → Dados filtrados, normalizados ou alinhados
curated/    → Dados curados e anotados para consumo
archive/    → Snapshots históricos para auditoria (lifecycle 180d)
```

A promoção entre camadas é **sempre adjacente** (`raw → processed → curated → archive`) e faz **cópia** — nenhum dado é alterado in-place.


### Stack

| Camada | Tecnologia |
|--------|-----------|
| Backend | Python 3.12+ / FastAPI (async) |
| ORM | SQLAlchemy 2.0 (async) + Alembic |
| Validação | Pydantic v2 |
| Object storage | MinIO (S3-compatible) |
| Database | PostgreSQL 16 |
| Frontend | Vanilla TypeScript + Vite + Plotly + Tailwind 4 |
| Testes | pytest + httpx + respx |
| Lint/Type | ruff + mypy |
| Observabilidade | prometheus-fastapi-instrumentator |

---

## Modelo de Dados

O coração do sistema é a tabela `datasets` no PostgreSQL:

```python
# app/models/dataset.py
class Dataset(Base):
    __tablename__ = "datasets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str]
    source: Mapped[SourceType]        # geo, ncbi_gene, pubmed, uniprot, upload
    external_id: Mapped[str]          # GSE2034, P04637, 32581362...
    layer: Mapped[DatasetLayer]       # raw, processed, curated, archive
    minio_bucket: Mapped[str]
    minio_prefix: Mapped[str]
    file_count: Mapped[int]
    total_size: Mapped[int | None]
    metadata_: Mapped[dict] = mapped_column(JSONB)  # {"source": "geo", "date": "2026-06-17", "version": "v1"}
    tags: Mapped[list[str]] = mapped_column(ARRAY(Text))
    created_at: Mapped[datetime]
    updated_at: Mapped[datetime]
```

Cada dataset carrega metadados JSONB obrigatórios (`source`, `date`, `version`) — validados no schema e auto-preenchidos se omitidos:

```python
# app/schemas/catalog.py
class DatasetCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=256)
    source: SourceType
    external_id: str = Field(..., min_length=1, max_length=128)
    layer: DatasetLayer = DatasetLayer.raw
    minio_bucket: str
    minio_prefix: str
    metadata_: dict[str, object] | None = None
    tags: list[str] | None = None

    @model_validator(mode="after")
    def _ensure_metadata(self) -> DatasetCreate:
        if self.metadata_ is None:
            self.metadata_ = {}
        if "source" not in self.metadata_:
            self.metadata_["source"] = str(self.source)
        if "date" not in self.metadata_:
            self.metadata_["date"] = datetime.now(UTC).date().isoformat()
        if "version" not in self.metadata_:
            self.metadata_["version"] = "v1"
        return self
```

---

## Promoção entre Camadas

A regra de ouro: **dados brutos são imutáveis**. A API bloqueia `DELETE` na camada `raw`, e o MinIO tem object-lock ativo.

Promover um dataset gera **cópia** dos objetos no MinIO + um registro de proveniência:

```python
# app/services/layer_service.py
_LAYER_ORDER = [
    DatasetLayer.raw,
    DatasetLayer.processed,
    DatasetLayer.curated,
    DatasetLayer.archive,
]

async def promote_dataset(session: AsyncSession, data: PromoteRequest) -> dict[str, object]:
    dataset = await session.get(Dataset, data.dataset_id)
    if not dataset:
        raise NotFoundError("Dataset not found")

    current_idx = _LAYER_ORDER.index(dataset.layer)
    target_idx = _LAYER_ORDER.index(data.target_layer)

    if target_idx != current_idx + 1:
        raise ServiceError(
            f"Cannot promote from {dataset.layer} to {data.target_layer}. "
            f"Only adjacent promotion is allowed."
        )

    # Copia objetos no MinIO (nunca move)
    mc = MinioClient()
    objects = await mc.list_objects(dataset.minio_bucket, prefix=dataset.minio_prefix)
    for obj in objects:
        await mc.copy_object(
            source_bucket=dataset.minio_bucket,
            source_object=obj["object_name"],
            dest_bucket=data.target_layer,
            dest_object=f"{dataset.minio_prefix}/{obj['object_name'].split('/')[-1]}",
        )

    old_layer = dataset.layer
    dataset.layer = data.target_layer
    dataset.minio_bucket = data.target_layer

    provenance = Provenance(
        dataset_id=dataset.id,
        action=ProvenanceAction.promotion,
        layer_from=old_layer,
        layer_to=data.target_layer,
    )
    session.add(provenance)
    await session.commit()

    return {"status": "completed", "source_layer": old_layer, "target_layer": data.target_layer}
```

---

## Proveniência em Grafo

Cada transformação registra ancestralidade. O endpoint `/provenance/{id}/graph` retorna o grafo completo — útil para auditoria e rastreamento de linhagem:

```python
# app/models/provenance.py
class Provenance(Base):
    __tablename__ = "provenance"

    id: Mapped[uuid.UUID]
    dataset_id: Mapped[uuid.UUID]          # FK → datasets
    source_dataset_id: Mapped[uuid.UUID | None]  # FK → datasets (optional)
    action: Mapped[ProvenanceAction]       # collection, promotion, pipeline, manual
    layer_from: Mapped[DatasetLayer | None]
    layer_to: Mapped[DatasetLayer | None]
    parameters: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime]
```

---

## API — Endpoints

### Catálogo

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/catalog` | Listar/buscar datasets (`?layer=&source=&q=&tags=`) |
| `GET` | `/catalog/stats` | Estatísticas (datasets por layer, storage por fonte) |
| `GET` | `/catalog/{id}` | Detalhes do dataset |
| `GET` | `/catalog/{id}/files` | Listar arquivos no MinIO |
| `GET` | `/catalog/{id}/download/{filename}` | Presigned URL para download |
| `POST` | `/catalog` | Criar dataset |
| `DELETE` | `/catalog/{id}` | Deletar (bloqueado se layer = raw) |

### Proveniência

| Método | Rota | Descrição |
|--------|------|-----------|
| `GET` | `/provenance/{dataset_id}` | Linhagem linear |
| `GET` | `/provenance/{dataset_id}/graph` | Grafo completo (ancestrais + descendentes) |

### Backup

| Método | Rota | Descrição |
|--------|------|-----------|
| `POST` | `/backup/trigger` | Disparar backup manual |
| `GET` | `/backup/jobs` | Listar jobs |
| `GET` | `/backup/jobs/{id}` | Detalhes do job |

---

## Frontend: Dashboard Científico

O frontend (Vanilla TypeScript + Vite + Plotly) tem 5 páginas:

- **Dashboard** — gráficos Plotly: datasets por layer, storage por fonte
- **Catálogo** — tabela com busca/filtros/paginação
- **Dataset Detail** — metadados, arquivos, timeline de proveniência
- **Camadas** — cards com contagem, botão de promover, histórico
- **Backup** — status dos jobs, disparo manual

---

## Uso Prático

### Catalogar um dataset

```bash
curl -X POST http://localhost:8002/catalog \
  -H "Content-Type: application/json" \
  -d '{
    "name": "GSE2034 - Breast Cancer Metastasis",
    "source": "geo",
    "external_id": "GSE2034",
    "layer": "raw",
    "minio_bucket": "raw",
    "minio_prefix": "geo/GSE2034"
  }'
```

### Promover para processed

```bash
curl -X POST http://localhost:8002/layers/promote \
  -H "Content-Type: application/json" \
  -d '{
    "dataset_id": "<uuid>",
    "target_layer": "processed",
    "notes": "Após FastQC + MultiQC"
  }'
```

### Ver proveniência

```bash
curl http://localhost:8002/provenance/<uuid>/graph
```

### Disparar backup

```bash
curl -X POST http://localhost:8002/backup/trigger
```

---

## Backup Automatizado

O scheduler roda em asyncio com verificações a cada hora:

- **Diário** às 2AM: copia dados para `archive/backups/daily/`
- **Semanal** domingo às 3AM: `archive/backups/weekly/`

```python
# app/tasks/backup_scheduler.py
async def run(self) -> None:
    while True:
        now = datetime.now(UTC)
        if await self._needs_backup(now):
            await self._run_backup()
        await asyncio.sleep(3600)
```

---

## Testes: 29 Testes com Mocks

A estratégia de testes combina:

- **Unitários** — mocks da sessão SQLAlchemy e do MinIO via fixtures no `conftest.py`
- **Integração** — requer PostgreSQL + MinIO reais em `localhost`, com `@pytest.mark.skipif`

```bash
# Unitários
uv run pytest tests/ -v

# Integração
uv run pytest tests/test_integration/ -v
```

---

## Lições Aprendidas

1. **Async é ótimo para I/O, péssimo para debug.** Testes com `pytest-asyncio` + mocks exigem cuidado com escopo das fixtures.

2. **Imutabilidade paga dividendos.** Ter dados raw protegidos por object-lock + bloqueio na API evita acidentes. Toda transformação gera um novo artefato — nada se perde.

3. **JSONB com schema validation.** Os metadados obrigatórios (`source`, `date`, `version`) são validados no Pydantic antes de chegar ao banco. O resto do JSONB é livre para cada fonte.

4. **MinIO + async não é trivial.** O cliente `minio-py` não é nativamente async. Fizemos um wrapper com `run_in_executor` para não bloquear o event loop.

5. **Promoção como cópia.** Copiar objetos entre buckets parece ineficiente, mas é a única forma de garantir que a camada raw permanece intacta. Em produção com dados grandes, um job assíncrono seria melhor.

6. **Frontend sem framework.** Vanilla TS + Vite + Plotly deu conta do recado para um dashboard científico. Menos dependência, mais controle.

---

## Repositório

O projeto faz parte de um monorepo maior (16 projetos de bioinformática). O código completo está em:

```
02-data-lake/
├── app/           → FastAPI backend
├── frontend/      → TypeScript SPA
├── tests/         → 29 testes
└── docker-compose.yml
```

---

Se você trabalha com dados científicos ou precisa de um catálogo de datasets com governança, espero que este projeto sirva de inspiração. A combinação **FastAPI + MinIO + PostgreSQL** é leve o suficiente para um laboratório acadêmico e robusta o bastante para produção.

Comentários e perguntas são bem-vindos!

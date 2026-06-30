# Plano de Melhorias — Biomedical Data Lake (Projeto 02)

**Versão:** 1.0  
**Data:** 2026-06-11  
**Baseado em:** Revisão do código atual vs. `docs/MANUAL-BOAS-PRATICAS.md` e `docs/README.md`

---

## Resumo

O Projeto 02 está funcionalmente completo (6 fases implementadas), mas possui lacunas em segurança, qualidade e conformidade com as boas práticas definidas no manual. Este documento organiza as melhorias em 3 fases, por ordem de prioridade.

---

## Fase 1 — Segurança e Conformidade (Crítico)

### 1.1 Autenticação e Autorização

**Problema:** A API do Data Lake não possui qualquer mecanismo de autenticação. Qualquer pessoa que alcance o endpoint pode criar, promover, listar ou fazer backup de datasets. Em produção (`bioinfo.run.place`), a API fica exposta via gateway.

**Solução:** Implementar autenticação JWT simétrica (mesmo padrão do Plantas Medicinais) com dois níveis de acesso:

| Papel | Acesso |
|---|---|
| `admin` | CRUD completo (criar, promover, deletar, backup) |
| `viewer` | Apenas leitura (listar, visualizar, baixar) |

**Arquivos a modificar/criar:**

```
app/
├── config.py                  # + SECRET_KEY, ADMIN_USERNAME, ADMIN_PASSWORD
├── models/admin.py            # Modelo Admin (SQLAlchemy)
├── schemas/auth.py            # TokenOut, LoginRequest
├── services/auth.py           # JWT create/verify + password hashing
├── api/auth.py                # POST /auth/login
├── dependencies.py            # require_admin, require_auth (papéis opcionais)
└── main.py                    # include auth router + CORS

tests/
└── test_api/test_auth.py      # Testes de login, token inválido, papel viewer vs admin
```

**Estimativa:** ~200 linhas Python, ~80 linhas testes  
**Dependências:** `python-jose[cryptography]` + `passlib[bcrypt]`

**Endpoint novo:**

```
POST /auth/login  →  { access_token, token_type }
```

**Proteção nos routers existentes:**

| Router | Endpoints Públicos | Endpoints Protegidos (admin) |
|---|---|---|
| `/catalog` | GET (list, get, files, download, stats) | POST (create) |
| `/layers` | GET /history | POST /promote |
| `/backup` | GET /jobs | POST /trigger |

---

### 1.2 Imutabilidade de Dados Brutos

**Problema:** O manual de boas práticas estabelece que "dados brutos nunca devem ser alterados" (`raw = somente leitura`). Atualmente, a API permite criar datasets diretamente no layer `raw` sem restrição, e o MinIO client expõe `delete()` sem verificação de camada.

**Solução:** Implementar proteção em duas camadas:

1. **Backend (API):** Bloquear deleção de datasets no layer `raw` via endpoint. Validar que um dataset raw não pode ter `file_count` alterado depois de criado.
2. **MinIO (infra):** Configurar o bucket `raw` como objeto lock (modo GOVERNANCE ou COMPLIANCE) via `mc lock` no script de setup.

**Arquivos a modificar:**

```
app/
├── storage/minio_client.py    # + lock_bucket(), só executa se bucket raw não existir ainda
├── api/catalog.py             # DELETE /catalog/{id} rejeita se layer == raw
├── api/layers.py              # Promote de volta para raw é bloqueado

docker-compose.yml             # + script init-buckets com mc lock
scripts/init-buckets.sh        # Novo — cria buckets + aplica lock + política de imutabilidade
```

**Estimativa:** ~100 linhas Python, ~30 linhas shell script

---

### 1.3 Metadados Obrigatórios

**Problema:** O manual exige que todo arquivo possua metadados JSON (`source`, `date`, `version`). Atualmente, o campo `metadata_` no Dataset é opcional e não validado.

**Solução:**

1. **Schema:** Validar que `metadata_` contenha ao menos `source`, `date` e `version` no `DatasetCreate`.
2. **Tag automática:** Ao fazer upload via MinIO, anexar tags `source`, `date`, `version` automaticamente.
3. **Migração:** Script para backfill de datasets existentes sem metadados.

**Arquivos a modificar:**

```
app/
├── schemas/catalog.py         # Validar campos obrigatórios em metadata_
├── api/catalog.py             # Garantir metadata_ default se não fornecido
├── storage/minio_client.py    # upload() anexa tags automaticamente

scripts/backfill-metadata.py   # Script avulso para preencher datasets antigos
```

**Estimativa:** ~60 linhas Python

---

## Fase 2 — Qualidade e Manutenibilidade (Importante)

### 2.1 Extrair Services Layer

**Problema:** Lógica de negócio está diretamente nos routers (`app/api/`). Isso dificulta testar a lógica isoladamente e viola separação de responsabilidades.

**Solução:** Extrair a lógica para `app/services/`:

```
app/services/
├── __init__.py
├── catalog_service.py     # CRUD de datasets, stats, files
├── layer_service.py       # Promote (validação + copy + provenance)
├── provenance_service.py  # Lineage + graph building
├── backup_service.py      # Trigger, list, run_backup
└── minio_service.py       # Encapsula MinioClient + regras de negócio
```

Cada service recebe `AsyncSession` como dependência e retorna dados estruturados. Os routers ficam finos (só parsing de request/response).

**Arquivos a modificar:**

```
app/
├── services/catalog_service.py    # Novo
├── services/layer_service.py      # Novo
├── services/provenance_service.py # Novo
├── services/backup_service.py     # Novo
├── services/minio_service.py      # Novo
├── api/catalog.py                 # Refatorar: delegar para services
├── api/layers.py                  # Refatorar: delegar para services
├── api/provenance.py              # Refatorar: delegar para services
├── api/backup.py                  # Refatorar: delegar para services

tests/
├── test_services/
│   ├── test_catalog_service.py    # Testes unitários dos services
│   ├── test_layer_service.py
│   ├── test_provenance_service.py
│   └── test_backup_service.py
```

**Estimativa:** ~400 linhas Python refatoradas, ~200 linhas novos testes  
**Mitigação de risco:** Refatorar um router por vez, mantendo testes existentes verdes.

---

### 2.2 Testes de Integração

**Problema:** Todos os 29 testes usam mocks para DB e MinIO. Não há garantia de que o sistema funciona com PostgreSQL e MinIO reais.

**Solução:** Adicionar testes de integração usando `testcontainers`:

```bash
pip install testcontainers[postgres]
```

**Arquivos novos:**

```
tests/
├── conftest_integration.py        # Fixtures: postgres container, minio container, app client
└── test_integration/
    ├── test_catalog_integration.py    # CRUD real → PostgreSQL + MinIO
    ├── test_layers_integration.py     # Promote real com copy de objeto
    └── test_backup_integration.py     # Backup real com verificação no MinIO

docker-compose.test.yml               # Alternativa sem testcontainers (opcional)
```

**Estimativa:** ~300 linhas Python  
**Riscos:** Testcontainers requer Docker. Pode ser lento (30-60s para subir containers).

---

### 2.3 Script de Seed

**Problema:** Não há dados de exemplo para testar o frontend ou a API manualmente.

**Solução:** Criar `scripts/seed-example.sh` que popula:
- 3 datasets no layer raw (GEO, NCBI, upload simulado)
- 1 promoção raw → processed
- 1 promoção processed → curated
- 1 job de backup

**Arquivos novos:**

```
scripts/
└── seed-example.sh      # Usa curl para POST nos endpoints + mc para upload no MinIO
```

**Estimativa:** ~60 linhas shell script

---

### 2.4 CI/CD

**Problema:** Sem pipeline automatizada.

**Solução:** Criar GitHub Actions workflow:

```
.github/
└── workflows/
    └── data-lake.yml
```

**Passos do workflow:**
1. Checkout
2. Setup Python 3.12 + uv
3. Ruff check
4. Mypy check
5. Pytest (unitários)
6. Build Docker image
7. (Opcional) Push para registry

**Estimativa:** ~50 linhas YAML

---

## Fase 3 — Qualidade de Vida (Baixa Prioridade)

### 3.1 Pre-commit Hooks

**Arquivo novo:** `.pre-commit-config.yaml`

```yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.8.0
    hooks:
      - id: ruff
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.13.0
    hooks:
      - id: mypy
        args: [--no-strict-optional]
```

**Instalação:** `pre-commit install`

---

### 3.2 Observabilidade (Prometheus + Grafana)

**Arquivos a modificar:**

```
app/
├── main.py                    # + Prometheus metrics middleware
├── config.py                  # + METRICS_ENABLED

docker-compose.yml (root)      # + prometheus, grafana serviços (opcional)
```

**Dependência:** `prometheus-fastapi-instrumentator`

---

### 3.3 Frontend — Melhorias de UX

| Melhoria | Descrição | Arquivos |
|---|---|---|
| Loading states em filtros | Mostrar spinner ao aplicar filtros na tabela | `pages/catalog.ts`, `pages/backup.ts` |
| Responsividade | Sidebar vira menu hamburger em mobile | `components/layout.ts`, `components/sidebar.ts` |
| Toast global | Sistema de notificações centralizado | `components/toast.ts` |
| Confirmação em ações destrutivas | Modal antes de promover/deletar | `components/modal.ts` |

**Estimativa:** ~200 linhas TypeScript

---

### 3.4 Documentação Visual

- Diagrama de arquitetura (Mermaid) no `README.md`
- Swagger/OpenAPI já funciona em `/api/lake/docs`

---

## Resumo de Esforço

| Fase | Itens | Estimativa (linhas) | Complexidade |
|---|---|---|---|
| **Fase 1** — Segurança | Auth JWT + Imutabilidade + Metadados | ~400 Python + ~30 shell | Média |
| **Fase 2** — Qualidade | Services layer + Testes integração + Seed + CI/CD | ~900 Python/YAML + ~60 shell | Alta |
| **Fase 3** — UX | Pre-commit + Observabilidade + Frontend + Docs | ~300 TS/Python/YAML | Baixa |
| **Total** | 11 itens | ~1700 | — |

---

## Ordem Recomendada de Implementação

```
Fase 1.1 ─► Fase 1.2 ─► Fase 1.3
    │
    ▼
Fase 2.1 ─► Fase 2.2 ─► Fase 2.3 ─► Fase 2.4
    │
    ▼
Fase 3.1 ─► Fase 3.2 ─► Fase 3.3 ─► 3.4
```

Cada fase é autossuficiente e pode ser entregue independentemente.

---

## Critérios de Aceitação

Ao final de cada fase:

- **Fase 1:** API com autenticação JWT funcionando; buckets raw protegidos; metadados validados na criação.
- **Fase 2:** Services extraídos; testes unitários nos services; CI passando no GitHub; seed funcional.
- **Fase 3:** Pre-commit configurado; métricas no endpoint `/metrics`; frontend responsivo; diagrama no README.

from __future__ import annotations

import enum


class DatasetLayer(enum.StrEnum):
    raw = "raw"
    processed = "processed"
    curated = "curated"
    archive = "archive"


class SourceType(enum.StrEnum):
    geo = "geo"
    ncbi_gene = "ncbi_gene"
    pubmed = "pubmed"
    uniprot = "uniprot"
    upload = "upload"


class ProvenanceAction(enum.StrEnum):
    collection = "collection"
    promotion = "promotion"
    pipeline = "pipeline"
    manual = "manual"


class BackupType(enum.StrEnum):
    daily = "daily"
    weekly = "weekly"
    manual = "manual"


class BackupStatus(enum.StrEnum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"

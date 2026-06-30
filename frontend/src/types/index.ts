export interface Dataset {
  id: string
  name: string
  source: string
  external_id: string
  layer: string
  minio_bucket: string
  minio_prefix: string
  file_count: number
  total_size: number | null
  metadata_: Record<string, unknown> | null
  tags: string[] | null
  created_at: string
  updated_at: string
}

export interface DatasetList {
  items: Dataset[]
  total: number
}

export interface DatasetFile {
  object_name: string
  etag: string | null
  size: number | null
  last_modified: string | null
}

export interface DatasetStats {
  datasets_per_layer: Record<string, number>
  storage_per_source: Record<string, number>
}

export interface PromoteRequest {
  dataset_id: string
  target_layer: string
  notes?: string
}

export interface PromoteResult {
  id: string
  dataset_id: string
  source_layer: string
  target_layer: string
  status: string
  message: string
}

export interface LayerHistoryItem {
  id: string
  dataset_id: string
  action: string
  layer_from: string | null
  layer_to: string | null
  parameters: Record<string, unknown> | null
  created_at: string
}

export interface ProvenanceItem {
  id: string
  dataset_id: string
  source_dataset_id: string | null
  action: string
  layer_from: string | null
  layer_to: string | null
  parameters: Record<string, unknown> | null
  created_at: string
}

export interface ProvenanceGraph {
  nodes: Record<string, unknown>[]
  edges: Record<string, unknown>[]
}

export interface BackupJob {
  id: string
  type: string
  status: string
  target_path: string
  total_size: number | null
  file_count: number | null
  started_at: string | null
  completed_at: string | null
  error_message: string | null
  created_at: string
}

export interface BackupJobList {
  items: BackupJob[]
  total: number
}

export interface BackupTriggerResult {
  job_id: string
  status: string
  message: string
}

export interface Pagination {
  limit: number
  offset: number
  total: number
}

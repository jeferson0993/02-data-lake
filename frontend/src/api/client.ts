import type { BackupJobList, BackupTriggerResult, Dataset, DatasetFile, DatasetList, DatasetStats, LayerHistoryItem, PromoteRequest, PromoteResult, ProvenanceGraph, ProvenanceItem } from '../types'

const BASE = '/api/lake'

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${url}`, {
    headers: { 'Content-Type': 'application/json', ...init?.headers },
    ...init,
  })
  if (!res.ok) {
    const msg = await res.json().then((b) => b.detail).catch(() => res.statusText)
    throw new Error(msg || `Erro ${res.status}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

export const api = {
  catalog: {
    list(params?: { layer?: string; source?: string; q?: string; tags?: string; limit?: number; offset?: number }) {
      const q = new URLSearchParams()
      if (params?.layer) q.set('layer', params.layer)
      if (params?.source) q.set('source', params.source)
      if (params?.q) q.set('q', params.q)
      if (params?.tags) q.set('tags', params.tags)
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      return fetchJson<DatasetList>(`/catalog?${q}`)
    },
    get(id: string) {
      return fetchJson<Dataset>(`/catalog/${id}`)
    },
    files(id: string) {
      return fetchJson<DatasetFile[]>(`/catalog/${id}/files`)
    },
    download(id: string, filename: string) {
      return `${BASE}/catalog/${id}/download/${encodeURIComponent(filename)}`
    },
    stats() {
      return fetchJson<DatasetStats>('/catalog/stats')
    },
  },
  layers: {
    promote(data: PromoteRequest) {
      return fetchJson<PromoteResult>('/layers/promote', { method: 'POST', body: JSON.stringify(data) })
    },
    history(params?: { limit?: number; offset?: number }) {
      const q = new URLSearchParams()
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      return fetchJson<{ items: LayerHistoryItem[]; total: number }>(`/layers/history?${q}`)
    },
  },
  provenance: {
    get(id: string) {
      return fetchJson<ProvenanceItem[]>(`/provenance/${id}`)
    },
    graph(id: string) {
      return fetchJson<ProvenanceGraph>(`/provenance/${id}/graph`)
    },
  },
  backup: {
    trigger() {
      return fetchJson<BackupTriggerResult>('/backup/trigger', { method: 'POST' })
    },
    jobs(params?: { limit?: number; offset?: number }) {
      const q = new URLSearchParams()
      if (params?.limit) q.set('limit', String(params.limit))
      if (params?.offset) q.set('offset', String(params.offset))
      return fetchJson<BackupJobList>(`/backup/jobs?${q}`)
    },
    job(id: string) {
      return fetchJson<BackupJobList>(`/backup/jobs/${id}`)
    },
  },
}

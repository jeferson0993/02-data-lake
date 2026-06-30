import { api } from '../api/client'
import { renderLayout, renderError, renderLoading } from '../components/layout'
import { renderTable, renderPagination, bindPagination, type Column } from '../components/table'
import { showToast } from '../components/toast'
import type { BackupJob } from '../types'

const LIMIT = 20
let currentOffset = 0

export async function backupPage(): Promise<string> {
  currentOffset = 0
  const layout = renderLayout(renderLoading())
  loadBackups()
  return layout
}

async function loadBackups() {
  const container = document.getElementById('page-content')
  if (!container) return

  try {
    const result = await api.backup.jobs({ limit: LIMIT, offset: currentOffset })

    const columns: Column<BackupJob>[] = [
      { key: 'type', label: 'Tipo', render: (j) => badge(j.type) },
      { key: 'status', label: 'Status', render: (j) => statusBadge(j.status) },
      { key: 'target_path', label: 'Caminho' },
      { key: 'file_count', label: 'Arquivos', render: (j) => j.file_count != null ? String(j.file_count) : '-' },
      { key: 'total_size', label: 'Tamanho', render: (j) => j.total_size != null ? formatBytes(j.total_size) : '-' },
      { key: 'created_at', label: 'Criado', render: (j) => formatDate(j.created_at) },
      { key: 'completed_at', label: 'Concluído', render: (j) => j.completed_at ? formatDate(j.completed_at) : '-' },
    ]

    container.innerHTML = `
      <div class="flex items-center justify-between mb-6">
        <h2 class="text-xl font-bold text-slate-800">Backups</h2>
        <button id="btn-trigger-backup"
                class="bg-sky-600 hover:bg-sky-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors cursor-pointer flex items-center gap-2">
          <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/>
          </svg>
          Novo Backup Manual
        </button>
      </div>
      ${renderTable({ columns, items: result.items, emptyMsg: 'Nenhum backup realizado ainda.' })}
      ${renderPagination(currentOffset, LIMIT, result.total)}
    `

    document.getElementById('btn-trigger-backup')?.addEventListener('click', triggerBackup)
    bindPagination(container, (offset) => { currentOffset = offset; loadBackups() })
  } catch {
    container.innerHTML = renderError('Erro ao carregar jobs de backup.')
  }
}

async function triggerBackup() {
  const btn = document.getElementById('btn-trigger-backup') as HTMLButtonElement
  if (!btn) return
  btn.disabled = true
  btn.innerHTML = 'Iniciando…'

  try {
    const result = await api.backup.trigger()
    showToast(`Backup ${result.status}: ${result.message}`, result.status === 'success' ? 'success' : 'error')
    setTimeout(() => loadBackups(), 1000)
  } catch (err) {
    showToast(`Erro: ${err instanceof Error ? err.message : 'Falha ao iniciar backup'}`, 'error')
  } finally {
    btn.disabled = false
    btn.innerHTML = `
      <svg class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"/>
      </svg>
      Novo Backup Manual
    `
  }
}

function badge(type: string): string {
  const colors: Record<string, string> = {
    full: 'bg-purple-100 text-purple-800',
    incremental: 'bg-cyan-100 text-cyan-800',
    manual: 'bg-sky-100 text-sky-800',
    scheduled: 'bg-slate-100 text-slate-800',
  }
  return `<span class="inline-block px-2 py-0.5 rounded-full text-xs font-medium ${colors[type] || 'bg-slate-100 text-slate-800'}">${type}</span>`
}

function statusBadge(status: string): string {
  const colors: Record<string, string> = {
    pending: 'bg-amber-100 text-amber-800',
    running: 'bg-blue-100 text-blue-800',
    completed: 'bg-emerald-100 text-emerald-800',
    failed: 'bg-red-100 text-red-800',
  }
  return `<span class="inline-block px-2 py-0.5 rounded-full text-xs font-medium ${colors[status] || 'bg-slate-100 text-slate-800'}">${status}</span>`
}

function formatBytes(bytes: number): string {
  if (bytes >= 1e12) return `${(bytes / 1e12).toFixed(1)} TB`
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`
  return `${bytes} B`
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

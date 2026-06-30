import { api } from '../api/client'
import { renderLayout, renderError, renderLoading } from '../components/layout'
import { renderTable, renderPagination, bindPagination, type Column } from '../components/table'
import type { Dataset } from '../types'
import { buildHref } from '../router'

const LIMIT = 20
let currentOffset = 0
let currentLayer = ''
let currentSource = ''
let currentQuery = ''

export async function catalogPage(): Promise<string> {
  currentOffset = 0
  currentLayer = ''
  currentSource = ''
  currentQuery = ''

  const layout = renderLayout(renderLoading())
  loadCatalog()
  return layout
}

async function loadCatalog() {
  const container = document.getElementById('page-content')
  if (!container) return

  try {
    const result = await api.catalog.list({
      layer: currentLayer || undefined,
      source: currentSource || undefined,
      q: currentQuery || undefined,
      limit: LIMIT,
      offset: currentOffset,
    })

    const columns: Column<Dataset>[] = [
      { key: 'name', label: 'Nome', render: (d) => `<a href="${buildHref(`/catalog/${d.id}`)}" data-link class="text-sky-600 hover:text-sky-800 font-medium">${d.name}</a>` },
      { key: 'source', label: 'Fonte' },
      { key: 'layer', label: 'Camada', render: (d) => layerBadge(d.layer) },
      { key: 'file_count', label: 'Arquivos' },
      { key: 'created_at', label: 'Criado em', render: (d) => formatDate(d.created_at) },
    ]

    container.innerHTML = `
      <div class="mb-6">
        <div class="flex flex-wrap gap-4 items-end">
          <div>
            <label class="block text-xs font-medium text-slate-500 mb-1">Busca</label>
            <input type="text" id="filter-q" value="${currentQuery}" placeholder="Nome ou external_id..."
                   class="border border-slate-300 rounded-lg px-3 py-2 text-sm w-64 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent" />
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-500 mb-1">Camada</label>
            <select id="filter-layer" class="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent">
              <option value="">Todas</option>
              <option value="raw" ${currentLayer === 'raw' ? 'selected' : ''}>Raw</option>
              <option value="processed" ${currentLayer === 'processed' ? 'selected' : ''}>Processed</option>
              <option value="curated" ${currentLayer === 'curated' ? 'selected' : ''}>Curated</option>
              <option value="archive" ${currentLayer === 'archive' ? 'selected' : ''}>Archive</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-slate-500 mb-1">Fonte</label>
            <select id="filter-source" class="border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-sky-500 focus:border-transparent">
              <option value="">Todas</option>
              <option value="public" ${currentSource === 'public' ? 'selected' : ''}>Public</option>
              <option value="internal" ${currentSource === 'internal' ? 'selected' : ''}>Internal</option>
              <option value="external" ${currentSource === 'external' ? 'selected' : ''}>External</option>
            </select>
          </div>
          <button id="btn-filter" class="bg-sky-600 hover:bg-sky-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors cursor-pointer">
            Filtrar
          </button>
        </div>
      </div>
      ${renderTable({ columns, items: result.items, emptyMsg: 'Nenhum dataset encontrado.' })}
      ${renderPagination(currentOffset, LIMIT, result.total)}
    `

    document.getElementById('btn-filter')?.addEventListener('click', applyFilters)
    document.getElementById('filter-q')?.addEventListener('keydown', (e) => { if (e.key === 'Enter') applyFilters() })
    bindPagination(container, (offset) => { currentOffset = offset; loadCatalog() })
  } catch {
    container.innerHTML = renderError('Erro ao carregar catálogo.')
  }
}

function applyFilters() {
  const q = (document.getElementById('filter-q') as HTMLInputElement)?.value || ''
  const layer = (document.getElementById('filter-layer') as HTMLSelectElement)?.value || ''
  const source = (document.getElementById('filter-source') as HTMLSelectElement)?.value || ''
  currentQuery = q
  currentLayer = layer
  currentSource = source
  currentOffset = 0
  loadCatalog()
}

function layerBadge(layer: string): string {
  const colors: Record<string, string> = {
    raw: 'bg-amber-100 text-amber-800',
    processed: 'bg-blue-100 text-blue-800',
    curated: 'bg-emerald-100 text-emerald-800',
    archive: 'bg-slate-100 text-slate-800',
  }
  return `<span class="inline-block px-2 py-0.5 rounded-full text-xs font-medium ${colors[layer] || 'bg-slate-100 text-slate-800'}">${layer}</span>`
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

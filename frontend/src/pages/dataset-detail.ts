import { api } from '../api/client'
import { renderLayout, renderError, renderLoading } from '../components/layout'
import { renderProvenanceGraph } from '../components/charts/provenance-graph'
import type { Dataset, DatasetFile, ProvenanceItem } from '../types'

export async function datasetDetailPage(params: Record<string, string>): Promise<string> {
  const id = params.id
  if (!id) return renderLayout(renderError('ID do dataset não informado.'))

  const layout = renderLayout(renderLoading())

  try {
    const [dataset, files, provenance] = await Promise.all([
      api.catalog.get(id),
      api.catalog.files(id),
      api.provenance.get(id),
    ])

    const container = document.getElementById('page-content')
    if (!container) return layout

    container.innerHTML = renderDetail(dataset, files, provenance)

    const graphBtn = document.getElementById('btn-show-graph')
    if (graphBtn) {
      graphBtn.addEventListener('click', async () => {
        try {
          const graph = await api.provenance.graph(id)
          const graphContainer = document.getElementById('provenance-graph-container')
          if (graphContainer) {
            graphContainer.innerHTML = '<div id="provenance-graph-plot"></div>'
            renderProvenanceGraph('provenance-graph-plot', graph)
          }
        } catch {
          const gc = document.getElementById('provenance-graph-container')
          if (gc) gc.innerHTML = '<p class="text-sm text-red-500">Erro ao carregar grafo.</p>'
        }
      })
    }
  } catch {
    const container = document.getElementById('page-content')
    if (container) container.innerHTML = renderError('Erro ao carregar detalhes do dataset.')
  }

  return layout
}

function renderDetail(dataset: Dataset, files: DatasetFile[], provenance: ProvenanceItem[]): string {
  const colors: Record<string, string> = {
    raw: 'bg-amber-100 text-amber-800',
    processed: 'bg-blue-100 text-blue-800',
    curated: 'bg-emerald-100 text-emerald-800',
    archive: 'bg-slate-100 text-slate-800',
  }

  return `
    <div class="max-w-4xl">
      <a href="/catalog" data-link class="text-sm text-sky-600 hover:text-sky-800 mb-4 inline-block">&larr; Voltar ao catálogo</a>

      <div class="bg-white rounded-xl border border-slate-200 p-6 mb-6">
        <div class="flex items-start justify-between mb-4">
          <div>
            <h2 class="text-2xl font-bold text-slate-800">${dataset.name}</h2>
            <p class="text-sm text-slate-500 mt-1">ID: ${dataset.id}</p>
          </div>
          <span class="px-3 py-1 rounded-full text-sm font-medium ${colors[dataset.layer] || 'bg-slate-100 text-slate-800'}">${dataset.layer}</span>
        </div>

        <div class="grid grid-cols-2 md:grid-cols-4 gap-4 mb-4">
          <div>
            <p class="text-xs text-slate-500 uppercase tracking-wider">Fonte</p>
            <p class="text-sm font-medium text-slate-700">${dataset.source}</p>
          </div>
          <div>
            <p class="text-xs text-slate-500 uppercase tracking-wider">External ID</p>
            <p class="text-sm font-medium text-slate-700">${dataset.external_id}</p>
          </div>
          <div>
            <p class="text-xs text-slate-500 uppercase tracking-wider">Bucket</p>
            <p class="text-sm font-medium text-slate-700">${dataset.minio_bucket}</p>
          </div>
          <div>
            <p class="text-xs text-slate-500 uppercase tracking-wider">Arquivos</p>
            <p class="text-sm font-medium text-slate-700">${dataset.file_count}</p>
          </div>
        </div>

        ${dataset.metadata_ ? `
          <div class="mb-4">
            <p class="text-xs text-slate-500 uppercase tracking-wider mb-1">Metadados</p>
            <pre class="text-xs bg-slate-50 rounded-lg p-3 overflow-x-auto">${JSON.stringify(dataset.metadata_, null, 2)}</pre>
          </div>
        ` : ''}

        ${dataset.tags && dataset.tags.length > 0 ? `
          <div class="flex flex-wrap gap-2">
            ${dataset.tags.map((t) => `<span class="px-2 py-0.5 bg-slate-100 text-slate-600 rounded text-xs">${t}</span>`).join('')}
          </div>
        ` : ''}
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-6 mb-6">
        <h3 class="text-lg font-semibold text-slate-800 mb-4">Arquivos</h3>
        ${files.length === 0
          ? '<p class="text-sm text-slate-400">Nenhum arquivo encontrado.</p>'
          : `
            <div class="overflow-x-auto">
              <table class="w-full text-sm">
                <thead>
                  <tr class="border-b border-slate-200 text-left">
                    <th class="pb-3 pr-4 font-medium text-slate-500 text-xs uppercase tracking-wider">Nome</th>
                    <th class="pb-3 pr-4 font-medium text-slate-500 text-xs uppercase tracking-wider">Tamanho</th>
                    <th class="pb-3 pr-4 font-medium text-slate-500 text-xs uppercase tracking-wider">Modificado</th>
                    <th class="pb-3"></th>
                  </tr>
                </thead>
                <tbody>
                  ${files.map((f) => `
                    <tr class="border-b border-slate-100 hover:bg-slate-50 transition-colors">
                      <td class="py-3 pr-4 text-slate-700 font-medium">${f.object_name}</td>
                      <td class="py-3 pr-4 text-slate-500">${f.size != null ? formatBytes(f.size) : '-'}</td>
                      <td class="py-3 pr-4 text-slate-500">${f.last_modified ? formatDate(f.last_modified) : '-'}</td>
                      <td class="py-3">
                        <a href="${api.catalog.download(dataset.id, f.object_name)}"
                           class="text-sky-600 hover:text-sky-800 text-xs font-medium"
                           download>Download</a>
                      </td>
                    </tr>
                  `).join('')}
                </tbody>
              </table>
            </div>
          `}
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-6 mb-6">
        <div class="flex items-center justify-between mb-4">
          <h3 class="text-lg font-semibold text-slate-800">Proveniência</h3>
          <button id="btn-show-graph"
                  class="text-sm text-sky-600 hover:text-sky-800 font-medium cursor-pointer">
            Ver grafo
          </button>
        </div>
        ${provenance.length === 0
          ? '<p class="text-sm text-slate-400">Nenhum registro de proveniência.</p>'
          : `
            <div class="space-y-3">
              ${provenance.map((p) => `
                <div class="flex items-start gap-3 text-sm">
                  <div class="w-2 h-2 mt-1.5 rounded-full bg-sky-500 shrink-0"></div>
                  <div>
                    <p class="text-slate-700">
                      <span class="font-medium">${p.action}</span>
                      ${p.layer_from ? `de <span class="font-medium">${p.layer_from}</span>` : ''}
                      ${p.layer_to ? `para <span class="font-medium">${p.layer_to}</span>` : ''}
                    </p>
                    <p class="text-xs text-slate-400">${formatDateTime(p.created_at)}</p>
                  </div>
                </div>
              `).join('')}
            </div>
          `}
        <div id="provenance-graph-container" class="mt-4"></div>
      </div>
    </div>
  `
}

function formatBytes(bytes: number): string {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`
  if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`
  if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`
  return `${bytes} B`
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit', year: 'numeric' })
}

function formatDateTime(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('pt-BR', {
    day: '2-digit', month: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit',
  })
}

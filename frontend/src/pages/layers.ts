import { api } from '../api/client'
import { renderLayout, renderError, renderLoading } from '../components/layout'
import { showConfirmModal } from '../components/modal'
import { renderTable, type Column } from '../components/table'
import { showToast } from '../components/toast'
import type { LayerHistoryItem } from '../types'
import { buildHref } from '../router'

const LAYERS = [
  { id: 'raw', label: 'Raw', desc: 'Dados brutos coletados diretamente das fontes.', color: 'bg-amber-100 border-amber-300 text-amber-800' },
  { id: 'processed', label: 'Processed', desc: 'Dados processados por pipelines bioinformáticos.', color: 'bg-blue-100 border-blue-300 text-blue-800' },
  { id: 'curated', label: 'Curated', desc: 'Dados curados e validados manualmente.', color: 'bg-emerald-100 border-emerald-300 text-emerald-800' },
  { id: 'archive', label: 'Archive', desc: 'Dados arquivados para preservação de longo prazo.', color: 'bg-slate-100 border-slate-300 text-slate-800' },
]

export async function layersPage(): Promise<string> {
  const layout = renderLayout(renderLoading())
  loadLayers()
  return layout
}

async function loadLayers() {
  const container = document.getElementById('page-content')
  if (!container) return

  try {
    const catalog = await api.catalog.list({ limit: 1000 })
    const history = await api.layers.history({ limit: 50 })

    const datasetsPerLayer: Record<string, number> = { raw: 0, processed: 0, curated: 0, archive: 0 }
    for (const ds of catalog.items) {
      datasetsPerLayer[ds.layer] = (datasetsPerLayer[ds.layer] || 0) + 1
    }

    container.innerHTML = `
      <div class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        ${LAYERS.map((layer) => `
          <div class="bg-white rounded-xl border ${layer.color.split(' ')[1]} p-6">
            <div class="flex items-center justify-between mb-3">
              <h3 class="text-lg font-bold">${layer.label}</h3>
              <span class="text-2xl font-bold">${datasetsPerLayer[layer.id] || 0}</span>
            </div>
            <p class="text-sm text-slate-500 mb-4">${layer.desc}</p>
            ${layer.id !== 'raw' ? `
              <div>
                <label class="block text-xs text-slate-500 mb-1">Dataset ID para promover</label>
                <div class="flex gap-2">
                  <input type="text" id="promote-input-${layer.id}"
                         placeholder="UUID do dataset..."
                         class="flex-1 border border-slate-300 rounded-lg px-3 py-1.5 text-xs focus:outline-none focus:ring-2 focus:ring-sky-500" />
                  <button data-target="${layer.id}" data-source="${prevLayer(layer.id)}"
                          class="promote-btn bg-sky-600 hover:bg-sky-700 text-white px-3 py-1.5 rounded-lg text-xs font-medium transition-colors cursor-pointer disabled:opacity-40 disabled:pointer-events-none">
                    Promover
                  </button>
                </div>
              </div>
            ` : `
              <p class="text-xs text-slate-400 italic">Camada inicial — não é possível promover para raw.</p>
            `}
          </div>
        `).join('')}
      </div>

      <div class="bg-white rounded-xl border border-slate-200 p-6">
        <h3 class="text-lg font-semibold text-slate-800 mb-4">Histórico de Promoções</h3>
        ${history.items.length === 0
          ? '<p class="text-sm text-slate-400">Nenhuma promoção registrada ainda.</p>'
          : renderTable({
              columns: [
                { key: 'action', label: 'Ação' },
                { key: 'layer_from', label: 'Camada Origem' },
                { key: 'layer_to', label: 'Camada Destino' },
                { key: 'dataset_id', label: 'Dataset',
                  render: (h: LayerHistoryItem) =>
                    `<a href="${buildHref(`/catalog/${h.dataset_id}`)}" data-link class="text-sky-600 hover:text-sky-800">${h.dataset_id.slice(0, 8)}…</a>` },
                { key: 'created_at', label: 'Data',
                  render: (h: LayerHistoryItem) => new Date(h.created_at).toLocaleDateString('pt-BR') },
              ] as Column<LayerHistoryItem>[],
              items: history.items,
              emptyMsg: 'Nenhum histórico.',
            })}
      </div>

    `

    bindPromoteButtons()
  } catch {
    container.innerHTML = renderError('Erro ao carregar camadas.')
  }
}

function prevLayer(layerId: string): string {
  const order = ['raw', 'processed', 'curated', 'archive']
  const idx = order.indexOf(layerId)
  return idx > 0 ? order[idx - 1] : ''
}

function bindPromoteButtons() {
  document.querySelectorAll<HTMLButtonElement>('.promote-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const targetLayer = btn.dataset.target!
      const input = document.getElementById(`promote-input-${targetLayer}`) as HTMLInputElement
      const datasetId = input?.value.trim()
      if (!datasetId) return

      const confirmed = await showConfirmModal(
        'Promover Dataset',
        `Confirmar promoção do dataset ${datasetId.slice(0, 8)}… para a camada ${targetLayer}?`,
        'Promover',
        'Cancelar',
        'bg-sky-600 hover:bg-sky-700',
      )
      if (!confirmed) return

      btn.disabled = true
      btn.textContent = 'Promovendo…'

      try {
        const result = await api.layers.promote({
          dataset_id: datasetId,
          target_layer: targetLayer,
        })
        showToast(`${result.status}: ${result.message}`, result.status === 'success' ? 'success' : 'error')
        if (result.status === 'success') {
          input.value = ''
          setTimeout(() => loadLayers(), 1500)
        }
      } catch (err) {
        showToast(`Erro: ${err instanceof Error ? err.message : 'Falha na promoção'}`, 'error')
      } finally {
        btn.disabled = false
        btn.textContent = 'Promover'
      }
    })
  })
}

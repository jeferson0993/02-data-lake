import { api } from '../api/client'
import { renderDatasetsPerLayerChart } from '../components/charts/datasets-per-layer'
import { renderStorageBySourceChart } from '../components/charts/storage-by-source'
import { renderLayout, renderError, renderLoading } from '../components/layout'

export async function dashboardPage(): Promise<string> {
  const layout = renderLayout(renderLoading())

  api.catalog.list({ limit: 1 }).then((list) => {
    const totalDatasets = list.total

    api.catalog.stats().then((stats) => {
      const container = document.getElementById('page-content')
      if (!container) return

      const totalLayers = Object.keys(stats.datasets_per_layer).length
      const totalSources = Object.keys(stats.storage_per_source).length
      const totalSize = Object.values(stats.storage_per_source).reduce((a, b) => a + b, 0)

      function formatBytes(bytes: number): string {
        if (bytes >= 1e12) return `${(bytes / 1e12).toFixed(1)} TB`
        if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`
        if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`
        if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`
        return `${bytes} B`
      }

      container.innerHTML = `
        <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <p class="text-sm text-slate-500 mb-1">Total de Datasets</p>
            <p class="text-3xl font-bold text-slate-800">${totalDatasets}</p>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <p class="text-sm text-slate-500 mb-1">Camadas</p>
            <p class="text-3xl font-bold text-slate-800">${totalLayers}</p>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <p class="text-sm text-slate-500 mb-1">Fontes de Dados</p>
            <p class="text-3xl font-bold text-slate-800">${totalSources}</p>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <p class="text-sm text-slate-500 mb-1">Armazenamento Total</p>
            <p class="text-3xl font-bold text-slate-800">${formatBytes(totalSize)}</p>
          </div>
        </div>
        <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <div id="chart-layers"></div>
          </div>
          <div class="bg-white rounded-xl border border-slate-200 p-6">
            <div id="chart-sources"></div>
          </div>
        </div>
      `

      renderDatasetsPerLayerChart('chart-layers', stats.datasets_per_layer)
      renderStorageBySourceChart('chart-sources', stats.storage_per_source)
    }).catch(() => {
      const container = document.getElementById('page-content')
      if (container) container.innerHTML = renderError('Erro ao carregar estatísticas.')
    })
  }).catch(() => {
    const container = document.getElementById('page-content')
    if (container) container.innerHTML = renderError('Erro ao conectar com a API.')
  })

  return layout
}

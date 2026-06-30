import Plotly from 'plotly.js-dist-min'

export function renderDatasetsPerLayerChart(containerId: string, data: Record<string, number>) {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1])
  const colors: Record<string, string> = {
    raw: '#f59e0b',
    processed: '#3b82f6',
    curated: '#10b981',
    archive: '#6b7280',
  }

  Plotly.newPlot(containerId, [{
    x: entries.map(([k]) => k),
    y: entries.map(([, v]) => v),
    type: 'bar',
    marker: {
      color: entries.map(([k]) => colors[k] || '#94a3b8'),
      line: { color: '#fff', width: 1 },
    },
    hovertemplate: '%{y} datasets<extra>%{x}</extra>',
  }], {
    title: { text: 'Datasets por Camada', font: { size: 16 } },
    margin: { t: 50, r: 20, b: 50, l: 50 },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: { family: 'Inter, system-ui, sans-serif' },
    xaxis: { gridcolor: '#e2e8f0' },
    yaxis: { gridcolor: '#e2e8f0', dtick: 1 },
  }, {
    responsive: true,
    displayModeBar: false,
  })
}

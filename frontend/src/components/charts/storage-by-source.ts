import Plotly from 'plotly.js-dist-min'

export function renderStorageBySourceChart(containerId: string, data: Record<string, number>) {
  const entries = Object.entries(data).filter(([, v]) => v > 0)
  const colors = ['#3b82f6', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899']

  function formatBytes(bytes: number): string {
    if (bytes >= 1e12) return `${(bytes / 1e12).toFixed(1)} TB`
    if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(1)} GB`
    if (bytes >= 1e6) return `${(bytes / 1e6).toFixed(1)} MB`
    if (bytes >= 1e3) return `${(bytes / 1e3).toFixed(1)} KB`
    return `${bytes} B`
  }

  Plotly.newPlot(containerId, [{
    labels: entries.map(([k]) => k),
    values: entries.map(([, v]) => v),
    type: 'pie',
    marker: {
      colors: colors.slice(0, entries.length),
      line: { color: '#fff', width: 2 },
    },
    textinfo: 'label+percent',
    hovertemplate: '%{label}<br>%{customdata}<extra></extra>',
    customdata: entries.map(([, v]) => formatBytes(v)),
    textposition: 'outside',
  }], {
    title: { text: 'Armazenamento por Fonte', font: { size: 16 } },
    margin: { t: 50, r: 20, b: 20, l: 20 },
    paper_bgcolor: 'transparent',
    font: { family: 'Inter, system-ui, sans-serif' },
    showlegend: true,
    legend: { orientation: 'h', y: -0.1 },
  }, {
    responsive: true,
    displayModeBar: false,
  })
}

import Plotly from 'plotly.js-dist-min'
import type { ProvenanceGraph } from '../../types'

export function renderProvenanceGraph(containerId: string, graph: ProvenanceGraph) {
  const nodeLabels = graph.nodes.map((n) => String(n.label || n.id || ''))
  const nodeIds = graph.nodes.map((n) => String(n.id || ''))
  const nodeMap = new Map(nodeIds.map((id, i) => [id, i]))

  const edgeTraces: Plotly.Data[] = graph.edges.map((e) => {
    const sourceIdx = nodeMap.get(String(e.source || ''))
    const targetIdx = nodeMap.get(String(e.target || ''))
    if (sourceIdx === undefined || targetIdx === undefined) return null

    const x0 = sourceIdx * 2
    const y0 = 0
    const x1 = targetIdx * 2
    const y1 = 0

    return {
      x: [x0, x1, null],
      y: [y0, y1, null],
      type: 'scatter',
      mode: 'lines',
      line: { color: '#94a3b8', width: 1.5 },
      hoverinfo: 'none',
      showlegend: false,
    } as Plotly.Data
  }).filter(Boolean) as Plotly.Data[]

  const nodeTrace: Plotly.Data = {
    x: nodeIds.map((_, i) => i * 2),
    y: nodeIds.map(() => 0),
    text: nodeLabels,
    type: 'scatter',
    mode: 'markers+text' as 'markers',
    marker: {
      size: 20,
      color: '#3b82f6',
      line: { color: '#fff', width: 2 },
    },
    textfont: { size: 11, color: '#1e293b' },
    textposition: 'bottom center',
    hoverinfo: 'text',
    showlegend: false,
  }

  Plotly.newPlot(containerId, [...edgeTraces, nodeTrace], {
    title: { text: 'Proveniência do Dataset', font: { size: 14 } },
    margin: { t: 40, r: 20, b: 60, l: 20 },
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: { family: 'Inter, system-ui, sans-serif' },
    xaxis: { visible: false, showgrid: false, zeroline: false },
    yaxis: { visible: false, showgrid: false, zeroline: false },
    height: 200,
  }, {
    responsive: true,
    displayModeBar: false,
  })
}

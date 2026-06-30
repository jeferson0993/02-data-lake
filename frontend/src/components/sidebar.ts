import { buildHref } from '../router'

export function renderSidebar(): string {
  const items = [
    { href: '/', label: 'Dashboard', icon: 'dashboard' },
    { href: '/catalog', label: 'Catálogo', icon: 'catalog' },
    { href: '/layers', label: 'Camadas', icon: 'layers' },
    { href: '/backup', label: 'Backup', icon: 'backup' },
  ]

  return `
    <aside class="w-64 bg-slate-900 text-slate-100 flex flex-col shrink-0">
      <div class="h-16 flex items-center px-6 border-b border-slate-700">
        <span class="text-lg font-bold tracking-tight">Data Lake</span>
      </div>
      <nav class="flex-1 py-4 space-y-1 px-3">
        ${items.map((item) => `
          <a href="${buildHref(item.href)}"
             data-link
             class="nav-link flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors text-slate-400 hover:text-slate-100 hover:bg-slate-800"
             data-route="${item.href}">
            ${iconFor(item.icon)}
            ${item.label}
          </a>
        `).join('')}
      </nav>
      <div class="px-6 py-4 border-t border-slate-700 text-xs text-slate-500">
        Bioinfo Platform
      </div>
    </aside>
  `
}

function iconFor(name: string): string {
  const icons: Record<string, string> = {
    dashboard: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 12l2-2m0 0l7-7 7 7M5 10v10a1 1 0 001 1h3m10-11l2 2m-2-2v10a1 1 0 01-1 1h-3m-6 0a1 1 0 001-1v-4a1 1 0 011-1h2a1 1 0 011 1v4a1 1 0 001 1m-6 0h6"/></svg>`,
    catalog: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 10h16M4 14h16M4 18h16"/></svg>`,
    layers: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"/></svg>`,
    backup: `<svg class="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3 3m0 0l-3-3m3 3V4"/></svg>`,
  }
  return icons[name] || ''
}

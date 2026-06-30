export interface Column<T> {
  key: string
  label: string
  render?: (item: T) => string
  class?: string
}

export function renderTable<T>({
  columns,
  items,
  emptyMsg = 'Nenhum registro encontrado.',
}: {
  columns: Column<T>[]
  items: T[]
  emptyMsg?: string
}): string {
  if (items.length === 0) {
    return `<p class="text-slate-400 text-sm py-8 text-center">${emptyMsg}</p>`
  }

  return `
    <div class="overflow-x-auto">
      <table class="w-full text-sm">
        <thead>
          <tr class="border-b border-slate-200 text-left">
            ${columns.map((col) => `
              <th class="pb-3 pr-4 font-medium text-slate-500 text-xs uppercase tracking-wider ${col.class || ''}">${col.label}</th>
            `).join('')}
          </tr>
        </thead>
        <tbody>
          ${items.map((item) => `
            <tr class="border-b border-slate-100 hover:bg-slate-50 transition-colors">
              ${columns.map((col) => `
                <td class="py-3 pr-4 text-slate-700 ${col.class || ''}">${col.render ? col.render(item) : String((item as Record<string, unknown>)[col.key] ?? '')}</td>
              `).join('')}
            </tr>
          `).join('')}
        </tbody>
      </table>
    </div>
  `
}

export function renderPagination(currentOffset: number, limit: number, total: number): string {
  const totalPages = Math.ceil(total / limit) || 1
  const currentPage = Math.floor(currentOffset / limit) + 1

  if (totalPages <= 1) return ''

  const prevOffset = Math.max(0, currentOffset - limit)
  const nextOffset = Math.min((totalPages - 1) * limit, currentOffset + limit)

  return `
    <div class="flex items-center justify-between mt-4 text-sm text-slate-500">
      <span>${total} registro${total !== 1 ? 's' : ''}</span>
      <div class="flex gap-2">
        <button data-page-offset="${prevOffset}" class="px-3 py-1.5 rounded border border-slate-200 hover:bg-slate-100 transition-colors ${currentPage <= 1 ? 'opacity-40 pointer-events-none' : 'cursor-pointer'}">
          Anterior
        </button>
        <span class="px-3 py-1.5 text-slate-600">${currentPage} de ${totalPages}</span>
        <button data-page-offset="${nextOffset}" class="px-3 py-1.5 rounded border border-slate-200 hover:bg-slate-100 transition-colors ${currentPage >= totalPages ? 'opacity-40 pointer-events-none' : 'cursor-pointer'}">
          Próximo
        </button>
      </div>
    </div>
  `
}

export function bindPagination(container: HTMLElement, cb: (offset: number) => void) {
  container.querySelectorAll<HTMLButtonElement>('[data-page-offset]').forEach((btn) => {
    btn.addEventListener('click', () => {
      cb(Number(btn.dataset.pageOffset))
    })
  })
}

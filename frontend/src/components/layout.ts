import { renderSidebar } from './sidebar'

export function renderLayout(content: string): string {
  return `
    <div class="flex min-h-screen">
      ${renderSidebar()}
      <main class="flex-1 flex flex-col">
        <header class="h-16 bg-white border-b border-slate-200 flex items-center px-8 shrink-0">
          <h1 id="page-title" class="text-lg font-semibold text-slate-800">Data Lake</h1>
        </header>
        <div id="page-content" class="flex-1 p-8 overflow-auto">
          ${content}
        </div>
      </main>
    </div>
  `
}

export function renderError(message: string): string {
  return `
    <div class="flex items-center justify-center h-64">
      <div class="text-center">
        <svg class="w-12 h-12 text-red-400 mx-auto mb-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L4.082 16.5c-.77.833.192 2.5 1.732 2.5z"/>
        </svg>
        <p class="text-slate-500">${message}</p>
      </div>
    </div>
  `
}

export function renderLoading(): string {
  return `
    <div class="flex items-center justify-center h-64">
      <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-slate-600"></div>
    </div>
  `
}

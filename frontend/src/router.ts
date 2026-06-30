type PageFn = (params: Record<string, string>) => string | Promise<string>

interface Route {
  pattern: RegExp
  keys: string[]
  fn: PageFn
}

const routes: Route[] = []
const BASE_PATH = import.meta.env.BASE_URL.replace(/\/+$/, '')

function extractParams(pattern: RegExp, keys: string[], path: string): Record<string, string> {
  const m = path.match(pattern)
  if (!m) return {}
  return keys.reduce((acc, k, i) => ({ ...acc, [k]: m[i + 1] }), {})
}

export function addRoute(pattern: string, fn: PageFn) {
  const keys: string[] = []
  const regexStr = pattern.replace(/:(\w+)/g, (_, k) => { keys.push(k); return '([^/]+)' })
  routes.push({ pattern: new RegExp(`^${regexStr}$`), keys, fn })
}

export function buildHref(href: string): string {
  if (href.startsWith(BASE_PATH + '/')) return href
  return BASE_PATH + (href.startsWith('/') ? href : '/' + href)
}

export async function navigate(href: string) {
  const normalized = href.startsWith(BASE_PATH + '/') ? href.slice(BASE_PATH.length) : href
  history.pushState(null, '', buildHref(normalized))
  await render()
}

export function getPath(): string {
  let path = location.pathname.replace(/\/+$/, '') || '/'
  if (BASE_PATH && path.startsWith(BASE_PATH)) {
    path = path.slice(BASE_PATH.length) || '/'
  }
  return path
}

export async function render() {
  const path = getPath()
  const app = document.getElementById('app')
  if (!app) return

  for (const route of routes) {
    const m = path.match(route.pattern)
    if (m) {
      const params = extractParams(route.pattern, route.keys, path)
      const result = await route.fn(params)
      app.innerHTML = result
      bindLinks(app)
      window.scrollTo(0, 0)
      initActiveRoute()
      return
    }
  }

  app.innerHTML = `<div class="flex items-center justify-center min-h-screen"><div class="text-center"><h1 class="text-6xl font-bold text-slate-300">404</h1><p class="mt-2 text-slate-500">Página não encontrada</p></div></div>`
}

function bindLinks(container: HTMLElement) {
  container.querySelectorAll<HTMLAnchorElement>('a[data-link]').forEach((a) => {
    a.addEventListener('click', (e) => {
      e.preventDefault()
      navigate(a.getAttribute('href') || '/')
    })
  })
}

function initActiveRoute() {
  document.querySelectorAll('.nav-link').forEach((link) => {
    const href = link.getAttribute('href')
    const path = getPath()
    link.classList.toggle('bg-slate-200', href === path)
    link.classList.toggle('text-slate-900', href === path)
    link.classList.toggle('text-slate-600', href !== path)
  })
}

window.addEventListener('popstate', () => render())

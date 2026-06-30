export function showToast(message: string, type: 'success' | 'error' | 'info' = 'info', duration = 4000) {
  const colors = {
    success: 'bg-emerald-600',
    error: 'bg-red-600',
    info: 'bg-sky-600',
  }

  let container = document.getElementById('global-toast-container')
  if (!container) {
    container = document.createElement('div')
    container.id = 'global-toast-container'
    container.className = 'fixed bottom-6 right-6 z-50 flex flex-col gap-2'
    document.body.appendChild(container)
  }

  const toast = document.createElement('div')
  toast.className = `${colors[type]} text-white px-4 py-2.5 rounded-lg text-sm shadow-lg transition-all duration-300 translate-y-2 opacity-0`
  toast.textContent = message
  container.appendChild(toast)

  requestAnimationFrame(() => {
    toast.classList.remove('translate-y-2', 'opacity-0')
  })

  setTimeout(() => {
    toast.classList.add('translate-y-2', 'opacity-0')
    setTimeout(() => toast.remove(), 300)
  }, duration)
}

export function showConfirmModal(
  title: string,
  message: string,
  confirmLabel = 'Confirmar',
  cancelLabel = 'Cancelar',
  confirmClass = 'bg-sky-600 hover:bg-sky-700',
): Promise<boolean> {
  return new Promise((resolve) => {
    const overlay = document.createElement('div')
    overlay.className = 'fixed inset-0 z-50 flex items-center justify-center bg-black/40'

    overlay.innerHTML = `
      <div class="bg-white rounded-xl shadow-2xl p-6 max-w-sm mx-4 w-full">
        <h3 class="text-lg font-semibold text-slate-800 mb-2">${title}</h3>
        <p class="text-sm text-slate-600 mb-6">${message}</p>
        <div class="flex gap-3 justify-end">
          <button id="modal-cancel"
                  class="px-4 py-2 rounded-lg text-sm font-medium text-slate-600 hover:bg-slate-100 transition-colors cursor-pointer">
            ${cancelLabel}
          </button>
          <button id="modal-confirm"
                  class="${confirmClass} text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors cursor-pointer">
            ${confirmLabel}
          </button>
        </div>
      </div>
    `

    document.body.appendChild(overlay)

    overlay.querySelector('#modal-cancel')?.addEventListener('click', () => {
      overlay.remove()
      resolve(false)
    })

    overlay.querySelector('#modal-confirm')?.addEventListener('click', () => {
      overlay.remove()
      resolve(true)
    })

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        overlay.remove()
        resolve(false)
      }
    })
  })
}

// v-dialog="{ close, label }": makes an overlay element an accessible modal dialog.
// Adds role/aria-modal/label, moves focus in, traps Tab, closes on Escape, and restores focus on close.
const FOCUSABLE = 'a[href],button:not([disabled]),input:not([disabled]),select:not([disabled]),textarea:not([disabled]),[tabindex]:not([tabindex="-1"])'

export default defineNuxtPlugin((nuxtApp) => {
  nuxtApp.vueApp.directive('dialog', {
    getSSRProps: () => ({}),
    mounted(el: any, binding: any) {
      el.setAttribute('role', 'dialog')
      el.setAttribute('aria-modal', 'true')
      if (binding.value?.label) el.setAttribute('aria-label', binding.value.label)
      el.tabIndex = -1
      const previous = document.activeElement as HTMLElement | null
      const focusables = (): HTMLElement[] =>
        Array.from(el.querySelectorAll(FOCUSABLE)).filter((n: any) => n.offsetParent !== null) as HTMLElement[]
      const onKeydown = (e: KeyboardEvent) => {
        if (e.key === 'Escape') {
          e.stopPropagation()
          el.__dialog.close?.()
        } else if (e.key === 'Tab') {
          const items = focusables()
          if (!items.length) return
          const first = items[0]!
          const last = items[items.length - 1]!
          if (e.shiftKey && (document.activeElement === first || document.activeElement === el)) {
            e.preventDefault(); last.focus()
          } else if (!e.shiftKey && document.activeElement === last) {
            e.preventDefault(); first.focus()
          }
        }
      }
      el.__dialog = { close: binding.value?.close, previous, onKeydown }
      el.addEventListener('keydown', onKeydown)
      ;(focusables()[0] || el).focus()
    },
    updated(el: any, binding: any) {
      if (el.__dialog) el.__dialog.close = binding.value?.close
    },
    unmounted(el: any) {
      if (!el.__dialog) return
      el.removeEventListener('keydown', el.__dialog.onKeydown)
      el.__dialog.previous?.focus?.()
    }
  })
})

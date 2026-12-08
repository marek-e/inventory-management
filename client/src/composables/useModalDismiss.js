import { watch, nextTick, onBeforeUnmount } from 'vue'

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

// Shared modal behaviour: Esc closes, Tab stays inside the panel, focus moves
// into the panel on open and returns to the previously focused element on close.
// Usage: useModalDismiss(() => props.isOpen, close, panelRef)
export function useModalDismiss(isOpen, close, panelRef) {
  let returnFocusTo = null

  const trapTab = (event) => {
    const panel = panelRef && panelRef.value
    if (!panel) return
    const items = [...panel.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null)
    if (!items.length) {
      event.preventDefault()
      panel.focus()
      return
    }
    const first = items[0]
    const last = items[items.length - 1]
    const active = document.activeElement
    if (!panel.contains(active)) {
      event.preventDefault()
      first.focus()
    } else if (event.shiftKey && (active === first || active === panel)) {
      event.preventDefault()
      last.focus()
    } else if (!event.shiftKey && active === last) {
      event.preventDefault()
      first.focus()
    }
  }

  const onKeydown = (event) => {
    if (event.key === 'Escape') {
      event.preventDefault()
      event.stopImmediatePropagation()
      close()
    } else if (event.key === 'Tab') {
      // Capture phase + stop: the modal owns Tab, so an underlying drawer trap never sees it.
      event.stopImmediatePropagation()
      trapTab(event)
    }
  }

  // Focusable now: attached, rendered, and not inside an inert region (e.g. a closed drawer).
  const isVisible = (el) => !!el && el.isConnected && el.offsetParent !== null && !el.closest('[inert]')

  const restoreFocus = () => {
    const target = returnFocusTo
    returnFocusTo = null
    // The trigger may be gone (a dropdown item, or a drawer that closed to make
    // room for the modal): fall back to the drawer's hamburger, then the profile trigger.
    const fallback = [
      document.getElementById('app-hamburger'),
      document.querySelector('.profile-menu button[aria-expanded]'),
    ].find(isVisible)
    const el = isVisible(target) ? target : fallback
    if (el && typeof el.focus === 'function') el.focus()
  }

  const stop = watch(
    isOpen,
    async (open) => {
      if (open) {
        returnFocusTo = document.activeElement
        document.addEventListener('keydown', onKeydown, true)
        await nextTick()
        // Wait one frame so focus moves that other components make while this
        // opens (e.g. the drawer returning focus to the hamburger) don't win.
        requestAnimationFrame(() => {
          const panel = panelRef && panelRef.value
          if (panel) {
            const target = panel.querySelector('[data-autofocus]') || panel
            target.focus()
          }
        })
      } else if (returnFocusTo !== null) {
        // Only restore after a real open -> close, not on the initial closed state.
        document.removeEventListener('keydown', onKeydown, true)
        restoreFocus()
      }
    },
    { immediate: true }
  )

  onBeforeUnmount(() => {
    stop()
    document.removeEventListener('keydown', onKeydown, true)
    if (returnFocusTo !== null) restoreFocus()
  })
}

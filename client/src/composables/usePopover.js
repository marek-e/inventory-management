import { ref, watch, onBeforeUnmount } from 'vue'

// Disclosure popover behaviour (DESIGN.md "Footer controls"): a button with
// aria-expanded opens a panel of plain buttons. Enter/Space toggle (native
// button), Esc closes and returns focus to the trigger, Tab moves through the
// items and closes only once focus leaves the whole control, and a pointer
// press outside closes it. No role="menu": no arrow-key behaviour is promised.
//
// Usage: const { isOpen, toggle, close, onKeydown, onFocusout } = usePopover(rootRef, triggerRef)
// Bind @keydown="onKeydown" and @focusout="onFocusout" on the root element.
export function usePopover(rootRef, triggerRef) {
  const isOpen = ref(false)

  const close = ({ returnFocus = false } = {}) => {
    if (!isOpen.value) return
    isOpen.value = false
    if (returnFocus && triggerRef.value) triggerRef.value.focus()
  }

  const toggle = () => {
    isOpen.value = !isOpen.value
  }

  const onKeydown = (event) => {
    if (event.key === 'Escape' && isOpen.value) {
      event.preventDefault()
      event.stopPropagation()
      close({ returnFocus: true })
    }
  }

  // Close when keyboard focus moves to something outside the control. A null
  // relatedTarget (e.g. Safari not focusing a clicked button) is left to the
  // pointer-outside handler so a click on an item is never swallowed.
  const onFocusout = (event) => {
    const next = event.relatedTarget
    if (next && rootRef.value && !rootRef.value.contains(next)) close()
  }

  const onPointerdownOutside = (event) => {
    if (rootRef.value && !rootRef.value.contains(event.target)) close()
  }

  watch(isOpen, (open) => {
    if (open) document.addEventListener('pointerdown', onPointerdownOutside, true)
    else document.removeEventListener('pointerdown', onPointerdownOutside, true)
  })

  onBeforeUnmount(() => {
    document.removeEventListener('pointerdown', onPointerdownOutside, true)
  })

  return { isOpen, toggle, close, onKeydown, onFocusout }
}

<template>
  <Teleport to="body">
    <Transition name="base-modal">
      <div v-if="open" class="base-modal-scrim" @click.self="close">
        <div
          ref="panelRef"
          class="base-modal-panel"
          :class="{ 'base-modal-wide': wide }"
          role="dialog"
          aria-modal="true"
          tabindex="-1"
          :aria-labelledby="titleId"
        >
          <header class="base-modal-header">
            <div class="base-modal-heading">
              <h2 :id="titleId" class="base-modal-title">{{ title }}</h2>
              <slot name="header-extra" />
            </div>
            <button type="button" class="base-modal-close" :aria-label="t('common.close')" @click="close">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false">
                <path d="M18 6 6 18M6 6l12 12" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </header>

          <div class="base-modal-body">
            <slot />
          </div>

          <footer v-if="$slots.footer" class="base-modal-footer">
            <slot name="footer" />
          </footer>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script>
// Shared across instances: unique title ids and a lock count so stacked
// modals only release body scroll when the last one closes.
let modalSeq = 0
let lockCount = 0
let savedOverflow = ''
</script>

<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import { useI18n } from '../composables/useI18n'
import { useModalDismiss } from '../composables/useModalDismiss'

const props = defineProps({
  open: { type: Boolean, required: true },
  title: { type: String, default: '' },
  wide: { type: Boolean, default: false }
})

const emit = defineEmits(['close'])

const { t } = useI18n()
const panelRef = ref(null)
const titleId = `base-modal-title-${++modalSeq}`

const close = () => emit('close')

useModalDismiss(() => props.open, close, panelRef)

let locked = false
const lockScroll = () => {
  if (locked) return
  locked = true
  if (lockCount++ === 0) {
    savedOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
  }
}
const unlockScroll = () => {
  if (!locked) return
  locked = false
  if (--lockCount === 0) document.body.style.overflow = savedOverflow
}

watch(() => props.open, (isOpen) => (isOpen ? lockScroll() : unlockScroll()), { immediate: true })
onBeforeUnmount(unlockScroll)
</script>

<style scoped>
.base-modal-scrim {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 1rem;
}

.base-modal-panel {
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 20px 50px rgba(15, 23, 42, 0.15);
  width: 100%;
  max-width: 700px;
  max-height: 90vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  outline: none;
}

.base-modal-wide {
  max-width: 900px;
}

.base-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  flex-shrink: 0;
}

.base-modal-heading {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  min-width: 0;
}

.base-modal-title {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  overflow-wrap: anywhere;
}

.base-modal-close {
  flex-shrink: 0;
  background: none;
  border: none;
  color: #64748b;
  cursor: pointer;
  padding: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 6px;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.base-modal-close:hover {
  background: #f1f5f9;
  color: #0f172a;
}

.base-modal-close:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.base-modal-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: 1.5rem;
}

.base-modal-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 1rem 1.5rem;
  border-top: 1px solid #e2e8f0;
  flex-shrink: 0;
}

@media (max-width: 639px) {
  .base-modal-scrim {
    padding: 0;
    align-items: flex-end;
  }

  .base-modal-panel,
  .base-modal-wide {
    max-width: none;
    max-height: 100dvh;
    height: 100%;
    border-radius: 0;
  }

  .base-modal-header {
    padding: 1rem;
  }

  .base-modal-body {
    padding: 1rem;
  }

  .base-modal-footer {
    padding: 0.75rem 1rem;
  }
}

.base-modal-enter-active,
.base-modal-leave-active {
  transition: opacity 0.2s ease;
}

.base-modal-enter-from,
.base-modal-leave-to {
  opacity: 0;
}

.base-modal-enter-active .base-modal-panel,
.base-modal-leave-active .base-modal-panel {
  transition: transform 0.2s ease;
}

.base-modal-enter-from .base-modal-panel,
.base-modal-leave-to .base-modal-panel {
  transform: scale(0.97);
}

@media (prefers-reduced-motion: reduce) {
  .base-modal-enter-active,
  .base-modal-leave-active,
  .base-modal-enter-active .base-modal-panel,
  .base-modal-leave-active .base-modal-panel {
    transition: none;
  }
}
</style>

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
              <X class="base-modal-close-icon" aria-hidden="true" />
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
import { X } from '@lucide/vue'
import { useI18n } from '../composables/useI18n'
import { useModalDismiss } from '../composables/useModalDismiss'

const props = defineProps({
  open: { type: Boolean, required: true },
  title: { type: String, default: '' },
  wide: { type: Boolean, default: false },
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

watch(
  () => props.open,
  (isOpen) => (isOpen ? lockScroll() : unlockScroll()),
  { immediate: true }
)
onBeforeUnmount(unlockScroll)
</script>

<style scoped>
.base-modal-close-icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.base-modal-scrim {
  position: fixed;
  inset: 0;
  background: var(--color-overlay);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: var(--z-modal);
  padding: var(--space-4);
}

.base-modal-panel {
  background: var(--color-surface);
  color: var(--color-text);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-lg);
  width: 100%;
  max-width: var(--modal-width);
  max-height: 100%;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  outline: none;
}

.base-modal-panel.base-modal-wide {
  max-width: var(--modal-width-wide);
}

.base-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
  padding: var(--space-4) var(--space-6);
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.base-modal-heading {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  min-width: 0;
}

.base-modal-title {
  margin: 0;
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  overflow-wrap: anywhere;
}

.base-modal-close {
  flex-shrink: 0;
  width: var(--control-height);
  height: var(--control-height);
  background: transparent;
  border: none;
  color: var(--color-text-muted);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-md);
  transition:
    background-color var(--duration-fast) var(--ease),
    color var(--duration-fast) var(--ease);
}

.base-modal-close:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.base-modal-close:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.base-modal-body {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior: contain;
  padding: var(--space-6);
}

.base-modal-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3);
  padding: var(--space-4) var(--space-6);
  border-top: 1px solid var(--color-border);
  flex-shrink: 0;
}

@media (max-width: 640px) {
  .base-modal-scrim {
    padding: 0;
    align-items: flex-end;
  }

  .base-modal-panel,
  .base-modal-panel.base-modal-wide {
    max-width: none;
    height: 100%;
    border-radius: 0;
  }

  .base-modal-header,
  .base-modal-body,
  .base-modal-footer {
    padding: var(--space-4);
  }
}

.base-modal-enter-active,
.base-modal-leave-active {
  transition: opacity var(--duration) var(--ease);
}

.base-modal-enter-from,
.base-modal-leave-to {
  opacity: 0;
}
</style>

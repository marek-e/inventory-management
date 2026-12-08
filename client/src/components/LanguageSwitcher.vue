<template>
  <div ref="root" class="language-switcher" @focusout="onFocusOut">
    <button
      ref="trigger"
      type="button"
      class="language-button"
      :class="{ collapsed }"
      :aria-expanded="isDropdownOpen"
      aria-controls="language-popover"
      :aria-label="collapsed ? localeName : undefined"
      :title="collapsed ? localeName : undefined"
      @click="toggleDropdown"
    >
      <Globe class="icon" aria-hidden="true" />
      <template v-if="!collapsed">
        <span class="language-label">{{ localeName }}</span>
        <ChevronUp class="icon-sm chevron" :class="{ 'chevron-open': isDropdownOpen }" aria-hidden="true" />
      </template>
    </button>
    <div v-if="isDropdownOpen" id="language-popover" class="popover">
      <button
        v-for="locale in availableLocales"
        :key="locale"
        type="button"
        class="popover-item"
        :class="{ active: currentLocale === locale }"
        :aria-pressed="currentLocale === locale"
        @click="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <Check v-if="currentLocale === locale" class="icon-sm" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onBeforeUnmount } from 'vue'
import { Globe, ChevronUp, Check } from '@lucide/vue'
import { useI18n } from '../composables/useI18n'

defineProps({
  collapsed: { type: Boolean, default: false }
})

const { currentLocale, setLocale, availableLocales, localeName } = useI18n()

const isDropdownOpen = ref(false)
const root = ref(null)
const trigger = ref(null)

const languageNames = {
  en: 'English',
  ja: '日本語'
}

const getLanguageName = (locale) => {
  return languageNames[locale] || locale
}

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value
}

const close = (returnFocus) => {
  isDropdownOpen.value = false
  if (returnFocus && trigger.value) trigger.value.focus()
}

const selectLanguage = (locale) => {
  setLocale(locale)
  close(true)
}

const onDocumentClick = (event) => {
  if (root.value && !root.value.contains(event.target)) isDropdownOpen.value = false
}

// Tabbing out of the switcher closes the popover. A null relatedTarget is a click
// elsewhere (handled by onDocumentClick) or a Safari click that doesn't move focus.
const onFocusOut = (event) => {
  if (isDropdownOpen.value && root.value && event.relatedTarget && !root.value.contains(event.relatedTarget)) {
    isDropdownOpen.value = false
  }
}

const onKeydown = (event) => {
  if (event.key === 'Escape') {
    event.stopPropagation()
    close(true)
  }
}

watch(isDropdownOpen, (open) => {
  if (open) {
    document.addEventListener('click', onDocumentClick)
    document.addEventListener('keydown', onKeydown)
  } else {
    document.removeEventListener('click', onDocumentClick)
    document.removeEventListener('keydown', onKeydown)
  }
})

onBeforeUnmount(() => {
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.language-switcher {
  position: relative;
}

.language-button {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  height: var(--control-height);
  padding: 0 var(--space-3);
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color var(--duration-fast) var(--ease);
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text);
}

.language-button.collapsed {
  justify-content: center;
  width: var(--control-height);
  padding: 0;
  border-color: transparent;
  background: transparent;
  color: var(--color-text-muted);
}

.language-button:hover {
  background: var(--color-surface-hover);
}

.language-button:focus-visible,
.popover-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
  flex-shrink: 0;
  color: var(--color-text-muted);
}

.icon-sm {
  width: var(--icon-size-sm);
  height: var(--icon-size-sm);
  flex-shrink: 0;
}

.language-label {
  flex: 1;
  text-align: left;
}

.chevron {
  color: var(--color-text-muted);
  transition: transform var(--duration) var(--ease);
}

.chevron-open {
  transform: rotate(180deg);
}

.popover {
  position: absolute;
  bottom: calc(100% + var(--space-2));
  left: 0;
  width: var(--popover-width);
  padding: var(--space-1);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-md);
  z-index: var(--z-popover);
}

.popover-item {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-3);
  height: var(--control-height);
  padding: 0 var(--space-3);
  background: none;
  border: none;
  border-radius: var(--radius-md);
  text-align: left;
  cursor: pointer;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text);
}

.popover-item:hover {
  background: var(--color-surface-hover);
}

.popover-item.active {
  background: var(--color-accent-subtle);
  color: var(--color-accent-text);
}

.language-name {
  flex: 1;
}
</style>

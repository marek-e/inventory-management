<template>
  <div
    ref="rootRef"
    class="language-switcher"
    @keydown="onKeydown"
    @focusout="onFocusout"
  >
    <button
      ref="triggerRef"
      type="button"
      class="language-button"
      :class="{ collapsed }"
      :aria-expanded="isOpen ? 'true' : 'false'"
      aria-controls="language-popover"
      :aria-label="t('language.buttonLabel', { name: localeName })"
      :title="collapsed ? localeName : undefined"
      @click="toggle"
    >
      <Globe class="icon" aria-hidden="true" />
      <template v-if="!collapsed">
        <span class="language-label">{{ localeName }}</span>
        <ChevronUp class="icon-sm chevron" :class="{ 'chevron-open': isOpen }" aria-hidden="true" />
      </template>
    </button>

    <div
      v-show="isOpen"
      id="language-popover"
      class="popover"
      role="group"
      :aria-label="t('language.selectLanguage')"
    >
      <button
        v-for="locale in availableLocales"
        :key="locale"
        type="button"
        class="popover-item"
        :class="{ active: currentLocale === locale }"
        :lang="locale"
        :aria-current="currentLocale === locale ? 'true' : undefined"
        @click="selectLanguage(locale)"
      >
        <span class="language-name">{{ getLanguageName(locale) }}</span>
        <Check v-if="currentLocale === locale" class="icon-sm" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { Globe, ChevronUp, Check } from '@lucide/vue'
import { useI18n } from '../composables/useI18n'
import { usePopover } from '../composables/usePopover'

defineProps({
  collapsed: { type: Boolean, default: false }
})

const { t, currentLocale, setLocale, availableLocales, localeName } = useI18n()

const rootRef = ref(null)
const triggerRef = ref(null)
const { isOpen, toggle, close, onKeydown, onFocusout } = usePopover(rootRef, triggerRef)

// Each language is named in its own language (endonym), so it stays
// recognisable whatever the current UI language is.
const languageNames = {
  en: 'English',
  ja: '日本語'
}

const getLanguageName = (locale) => languageNames[locale] || locale

const selectLanguage = (locale) => {
  setLocale(locale)
  close({ returnFocus: true })
}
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

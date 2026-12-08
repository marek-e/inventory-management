<template>
  <button
    v-if="collapsed"
    type="button"
    class="theme-single"
    :aria-label="t('theme.current', { theme: t('theme.' + preference) })"
    :title="t('theme.current', { theme: t('theme.' + preference) })"
    @click="cyclePreference"
  >
    <component :is="icons[preference]" class="icon" aria-hidden="true" />
  </button>
  <div v-else class="theme-group" role="group" :aria-label="t('theme.label')">
    <button
      v-for="option in preferences"
      :key="option"
      type="button"
      class="theme-option"
      :aria-pressed="preference === option"
      :aria-label="t('theme.' + option)"
      :title="t('theme.' + option)"
      @click="setPreference(option)"
    >
      <component :is="icons[option]" class="icon" aria-hidden="true" />
    </button>
  </div>
</template>

<script setup>
import { Sun, Moon, Monitor } from '@lucide/vue'
import { useTheme } from '../composables/useTheme'
import { useI18n } from '../composables/useI18n'

defineProps({
  collapsed: { type: Boolean, default: false },
})

const { t } = useI18n()
const { preference, preferences, setPreference, cyclePreference } = useTheme()
const icons = { light: Sun, dark: Moon, system: Monitor }
</script>

<style scoped>
.theme-group {
  display: flex;
  gap: var(--space-0-5);
  padding: var(--space-0-5);
  background: var(--color-surface-subtle);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
}

.theme-option,
.theme-single {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: var(--color-text-muted);
  cursor: pointer;
  transition:
    background-color var(--duration-fast) var(--ease),
    color var(--duration-fast) var(--ease);
}

.theme-option {
  flex: 1;
  height: var(--control-height-sm);
  border-radius: var(--radius-sm);
}

.theme-single {
  width: var(--control-height);
  height: var(--control-height);
  border-radius: var(--radius-md);
}

.theme-option:hover,
.theme-single:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.theme-option[aria-pressed='true'] {
  background: var(--color-surface);
  color: var(--color-accent-text);
  box-shadow: var(--shadow-xs);
}

.theme-option:focus-visible,
.theme-single:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}
</style>

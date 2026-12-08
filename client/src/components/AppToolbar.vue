<template>
  <header class="app-toolbar">
    <div class="toolbar-left">
      <button
        id="app-hamburger"
        type="button"
        class="hamburger"
        :aria-label="t('layout.openMenu')"
        :aria-expanded="drawerOpen"
        @click="openDrawer"
      >
        <Menu class="icon" aria-hidden="true" />
      </button>
      <h1 class="page-title">{{ route.meta.titleKey ? t(route.meta.titleKey) : "" }}</h1>
    </div>
    <FilterBar />
  </header>
</template>

<script setup>
import { useRoute } from 'vue-router'
import { Menu } from '@lucide/vue'
import FilterBar from './FilterBar.vue'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'

const { t } = useI18n()
const route = useRoute()
const { drawerOpen, openDrawer } = useSidebar()
</script>

<style scoped>
.app-toolbar {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
  min-height: var(--toolbar-height);
  padding: var(--space-2) var(--content-padding);
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  min-width: 0;
}

.page-title {
  font-size: var(--text-lg);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
  line-height: var(--leading-tight);
}

.hamburger {
  display: none;
  align-items: center;
  justify-content: center;
  width: var(--control-height);
  height: var(--control-height);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  cursor: pointer;
}

.hamburger:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.hamburger:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

@media (max-width: 1024px) {
  .hamburger {
    display: inline-flex;
  }

  .app-toolbar {
    padding: var(--space-2) var(--space-4);
  }
}
</style>

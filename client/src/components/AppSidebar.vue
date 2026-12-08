<template>
  <div class="sidebar-shell">
    <div v-if="isDrawer && drawerOpen" class="scrim" @click="closeDrawer"></div>
    <aside
      ref="sidebar"
      class="sidebar"
      :class="{ collapsed: isCollapsed, 'drawer-open': isDrawer && drawerOpen }"
      :inert="isDrawer && !drawerOpen"
    >
      <div class="brand">
        <template v-if="isCollapsed">
          <span class="monogram" :title="t('nav.companyName')" :aria-label="t('nav.companyName')" role="img">{{
            monogram
          }}</span>
        </template>
        <template v-else>
          <span class="brand-name">{{ t('nav.companyName') }}</span>
          <span class="brand-subtitle">{{ t('nav.subtitle') }}</span>
        </template>
      </div>

      <nav class="nav" :aria-label="t('nav.mainLabel')">
        <RouterLink
          v-for="item in navRoutes"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :title="isCollapsed ? t(item.meta.navKey) : undefined"
        >
          <component :is="icons[item.meta.icon]" class="icon" aria-hidden="true" />
          <span v-if="!isCollapsed" class="nav-label">{{ t(item.meta.navKey) }}</span>
          <span v-else class="visually-hidden">{{ t(item.meta.navKey) }}</span>
        </RouterLink>
      </nav>

      <div class="footer">
        <button
          v-if="!isDrawer"
          type="button"
          class="collapse-toggle"
          :aria-expanded="!collapsed"
          :aria-label="collapsed ? t('layout.expandSidebar') : t('layout.collapseSidebar')"
          :title="collapsed ? t('layout.expandSidebar') : t('layout.collapseSidebar')"
          @click="toggleCollapsed"
        >
          <PanelLeft v-if="collapsed" class="icon" aria-hidden="true" />
          <PanelLeftClose v-else class="icon" aria-hidden="true" />
        </button>
        <button
          v-else
          type="button"
          class="collapse-toggle"
          :aria-label="t('layout.closeMenu')"
          @click="closeDrawer(true)"
        >
          <X class="icon" aria-hidden="true" />
        </button>
        <ThemeToggle :collapsed="isCollapsed" />
        <LanguageSwitcher :collapsed="isCollapsed" />
        <ProfileMenu
          :collapsed="isCollapsed"
          @show-profile-details="$emit('show-profile-details')"
          @show-tasks="$emit('show-tasks')"
        />
      </div>
    </aside>
  </div>
</template>

<script setup>
import { ref, computed, watch, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter, RouterLink } from 'vue-router'
import {
  LayoutDashboard,
  Package,
  ShoppingCart,
  Wallet,
  TrendingUp,
  PackagePlus,
  BarChart3,
  PanelLeft,
  PanelLeftClose,
  X,
} from '@lucide/vue'
import ThemeToggle from './ThemeToggle.vue'
import LanguageSwitcher from './LanguageSwitcher.vue'
import ProfileMenu from './ProfileMenu.vue'
import { useI18n } from '../composables/useI18n'
import { useSidebar } from '../composables/useSidebar'

defineEmits(['show-profile-details', 'show-tasks'])

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])'

const icons = { LayoutDashboard, Package, ShoppingCart, Wallet, TrendingUp, PackagePlus, BarChart3 }

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const { collapsed, drawerOpen, toggleCollapsed, closeDrawer: closeDrawerState } = useSidebar()

const sidebar = ref(null)
const navRoutes = computed(() => router.options.routes.filter((r) => r.meta && r.meta.navKey))

const monogram = computed(() =>
  t('nav.companyName')
    .split(/\s+/)
    .filter(Boolean)
    .map((word) => word[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
)

// Drawer mode (same breakpoint string as the CSS)
const media = window.matchMedia('(max-width: 1024px)')
const isDrawer = ref(media.matches)
const isCollapsed = computed(() => collapsed.value && !isDrawer.value)
const onMediaChange = (e) => {
  isDrawer.value = e.matches
  if (!e.matches) closeDrawerState()
}

const closeDrawer = (returnFocus = true) => {
  const wasOpen = drawerOpen.value
  closeDrawerState()
  if (wasOpen && returnFocus) {
    nextTick(() => {
      const hamburger = document.getElementById('app-hamburger')
      if (hamburger) hamburger.focus()
    })
  }
}

const modalIsOpen = () => !!document.querySelector('[role="dialog"], [aria-modal="true"]')

const onKeydown = (event) => {
  if (!isDrawer.value || !drawerOpen.value || modalIsOpen()) return
  if (event.key === 'Escape') {
    // An open footer popover takes Esc first; the next Esc closes the drawer
    if (sidebar.value && [...sidebar.value.querySelectorAll('.popover')].some((el) => el.offsetParent !== null)) return
    event.preventDefault()
    closeDrawer(true)
    return
  }
  if (event.key !== 'Tab' || !sidebar.value) return
  const items = [...sidebar.value.querySelectorAll(FOCUSABLE)].filter((el) => el.offsetParent !== null)
  if (!items.length) return
  const first = items[0]
  const last = items[items.length - 1]
  const active = document.activeElement
  if (!sidebar.value.contains(active)) {
    event.preventDefault()
    first.focus()
  } else if (event.shiftKey && active === first) {
    event.preventDefault()
    last.focus()
  } else if (!event.shiftKey && active === last) {
    event.preventDefault()
    first.focus()
  }
}

watch(drawerOpen, async (open) => {
  if (open && isDrawer.value) {
    await nextTick()
    // inert is lifted on this tick; wait a frame for visibility to apply
    requestAnimationFrame(() => {
      const first = sidebar.value && sidebar.value.querySelector(FOCUSABLE)
      if (first) first.focus()
    })
  }
})

// Navigation closes the drawer and returns focus to the hamburger
watch(
  () => route.fullPath,
  () => {
    if (drawerOpen.value) closeDrawer(true)
  }
)

onMounted(() => {
  media.addEventListener('change', onMediaChange)
  document.addEventListener('keydown', onKeydown)
})

onBeforeUnmount(() => {
  media.removeEventListener('change', onMediaChange)
  document.removeEventListener('keydown', onKeydown)
})
</script>

<style scoped>
.sidebar-shell {
  position: relative;
  min-width: 0;
}

.sidebar {
  position: sticky;
  top: 0;
  z-index: var(--z-sticky);
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: var(--sidebar-width);
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  transition: width var(--duration) var(--ease);
}

.sidebar.collapsed {
  width: var(--sidebar-width-collapsed);
}

.brand {
  display: flex;
  flex-direction: column;
  justify-content: center;
  gap: var(--space-0-5);
  height: var(--toolbar-height);
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
  flex-shrink: 0;
}

.sidebar.collapsed .brand {
  align-items: center;
  padding: 0;
}

.brand-name {
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
  line-height: var(--leading-tight);
}

.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

.monogram {
  display: flex;
  align-items: center;
  justify-content: center;
  width: var(--control-height);
  height: var(--control-height);
  border-radius: var(--radius-md);
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
}

.nav {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-3);
  flex: 1;
  overflow-y: auto;
}

.nav-item {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: var(--control-height);
  padding: 0 var(--space-3);
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  text-decoration: none;
  transition:
    background-color var(--duration-fast) var(--ease),
    color var(--duration-fast) var(--ease);
}

.sidebar.collapsed .nav-item {
  justify-content: center;
  padding: 0;
}

.nav-item:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.nav-item.router-link-exact-active,
.nav-item[aria-current='page'] {
  background: var(--color-accent-subtle);
  color: var(--color-accent-text);
}

.nav-item:focus-visible,
.collapse-toggle:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.nav-label {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
  flex-shrink: 0;
}

.footer {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
  flex-shrink: 0;
}

.sidebar.collapsed .footer {
  align-items: center;
}

.collapse-toggle {
  display: flex;
  align-items: center;
  justify-content: center;
  align-self: flex-end;
  width: var(--control-height-sm);
  height: var(--control-height-sm);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  cursor: pointer;
}

.sidebar.collapsed .collapse-toggle {
  align-self: center;
}

.collapse-toggle:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip: rect(0 0 0 0);
  white-space: nowrap;
}

.scrim {
  position: fixed;
  inset: 0;
  background: var(--color-overlay);
  z-index: var(--z-overlay);
}

@media (max-width: 1024px) {
  /* The drawer and scrim are fixed here; drop the shell from the app grid so it
     doesn't claim an empty row above the content column. */
  .sidebar-shell {
    display: contents;
  }

  .sidebar,
  .sidebar.collapsed {
    position: fixed;
    top: 0;
    left: 0;
    bottom: 0;
    width: var(--sidebar-width);
    z-index: var(--z-drawer);
    transform: translateX(-100%);
    visibility: hidden;
    transition:
      transform var(--duration) var(--ease),
      visibility 0s linear var(--duration);
  }

  .sidebar.drawer-open {
    transform: translateX(0);
    visibility: visible;
    transition:
      transform var(--duration) var(--ease),
      visibility 0s;
  }
}
</style>

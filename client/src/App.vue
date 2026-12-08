<template>
  <div class="app">
    <a class="skip-link" href="#main-content">{{ t('nav.skipToContent') }}</a>

    <div class="app-chrome">
      <header class="top-nav">
        <div class="nav-container">
          <div class="logo">
            <h1>{{ t('nav.companyName') }}</h1>
            <span class="subtitle">{{ t('nav.subtitle') }}</span>
          </div>
          <nav class="nav-tabs" :aria-label="t('nav.mainLabel')">
            <router-link
              v-for="item in navItems"
              :key="item.path"
              :to="item.path"
              exact-active-class="active"
            >
              {{ t(item.navKey) }}
            </router-link>
          </nav>
          <LanguageSwitcher />
          <ProfileMenu
            :tasks="tasks"
            @show-profile-details="showProfileDetails = true"
            @show-tasks="showTasks = true"
          />
        </div>
      </header>
      <FilterBar />
    </div>

    <main id="main-content" class="main-content" tabindex="-1">
      <router-view />
    </main>

    <ProfileDetailsModal
      :is-open="showProfileDetails"
      @close="showProfileDetails = false"
    />

    <TasksModal
      :is-open="showTasks"
      :tasks="tasks"
      :load-error="tasksLoadError"
      @close="showTasks = false"
      @retry-load="loadTasks"
      @add-task="addTask"
      @delete-task="deleteTask"
      @toggle-task="toggleTask"
    />
  </div>
</template>

<script>
import { ref, shallowRef, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, describeApiError, isAbortError } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import FilterBar from './components/FilterBar.vue'
import ProfileMenu from './components/ProfileMenu.vue'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import LanguageSwitcher from './components/LanguageSwitcher.vue'

export default {
  name: 'App',
  components: {
    FilterBar,
    ProfileMenu,
    ProfileDetailsModal,
    TasksModal,
    LanguageSwitcher
  },
  setup() {
    const { currentUser, isMockTask, toggleMockTask, removeMockTask } = useAuth()
    const { t, currentLocale } = useI18n()
    const route = useRoute()
    const router = useRouter()

    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    // describeApiError() result; translated in a computed so it follows the locale.
    const tasksLoadFailure = shallowRef(null)

    // Nav is built from the routes (main.js): order and labels live there.
    const navItems = router.options.routes
      .filter(r => r.meta && r.meta.navKey)
      .map(r => ({ path: r.path, navKey: r.meta.navKey }))

    // Keep <html lang> and the document title in step with locale and route.
    watch(currentLocale, (locale) => {
      document.documentElement.lang = locale
    }, { immediate: true })

    watch([() => route.meta && route.meta.navKey, currentLocale], ([navKey]) => {
      const app = t('nav.companyName')
      document.title = navKey ? `${t(navKey)} | ${app}` : app
    }, { immediate: true })

    // Merge mock tasks from currentUser with API tasks
    const tasks = computed(() => {
      return [...currentUser.value.tasks, ...apiTasks.value]
    })

    const tasksLoadError = computed(() => {
      const failure = tasksLoadFailure.value
      return failure ? t(failure.key, failure.params) : ''
    })

    // A failure here must not break the shell: the mock tasks still show and
    // the error is kept (translated above) for the Tasks dialog.
    const loadTasks = async () => {
      tasksLoadFailure.value = null
      try {
        const data = await api.getTasks()
        apiTasks.value = Array.isArray(data) ? data : []
      } catch (err) {
        if (isAbortError(err)) return
        tasksLoadFailure.value = describeApiError(err)
        console.error('Failed to load tasks:', err)
      }
    }

    // TasksModal awaits these handlers (onAddTask/onDeleteTask/onToggleTask):
    // they resolve on success and rethrow the API error so the modal keeps the
    // form and shows describeApiError() inline.
    const addTask = async (taskData) => {
      try {
        const newTask = await api.createTask(taskData)
        // Newest first, matching GET /api/tasks
        apiTasks.value = [newTask, ...apiTasks.value]
      } catch (err) {
        console.error('Failed to add task:', err)
        throw err
      }
    }

    const deleteTask = async (taskId) => {
      if (isMockTask(taskId)) {
        removeMockTask(taskId)
        return
      }
      try {
        await api.deleteTask(taskId)
        apiTasks.value = apiTasks.value.filter(task => task.id !== taskId)
      } catch (err) {
        console.error('Failed to delete task:', err)
        throw err
      }
    }

    const toggleTask = async (taskId) => {
      if (isMockTask(taskId)) {
        toggleMockTask(taskId)
        return
      }
      try {
        const updatedTask = await api.toggleTask(taskId)
        apiTasks.value = apiTasks.value.map(task => (task.id === taskId ? updatedTask : task))
      } catch (err) {
        console.error('Failed to toggle task:', err)
        throw err
      }
    }

    onMounted(loadTasks)

    return {
      t,
      navItems,
      showProfileDetails,
      showTasks,
      tasks,
      tasksLoadError,
      loadTasks,
      addTask,
      deleteTask,
      toggleTask
    }
  }
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html {
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}

body {
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
  background: #f8fafc;
  color: #1e293b;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}

.app {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

/* Flex/grid children default to min-width: auto, which lets a wide table or
   chart stretch the whole page. Every shell child may shrink to the viewport. */
.app > * {
  min-width: 0;
}

/* ---------- Accessibility utilities ---------- */

/* Visually hidden but read by assistive tech. */
.sr-only {
  position: absolute !important;
  width: 1px !important;
  height: 1px !important;
  padding: 0 !important;
  margin: -1px !important;
  overflow: hidden !important;
  clip: rect(0, 0, 0, 0) !important;
  white-space: nowrap !important;
  border: 0 !important;
}

/* One visible focus ring for every focusable element (keyboard focus only). */
:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

/* Programmatic focus targets (main landmark, dialog panels) need no ring. */
[tabindex="-1"]:focus:not(:focus-visible) {
  outline: none;
}

.skip-link {
  position: absolute;
  top: 0.5rem;
  left: 0.5rem;
  z-index: 1100;
  padding: 0.5rem 1rem;
  background: #0f172a;
  color: #ffffff;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  transform: translateY(-200%);
}

.skip-link:focus {
  transform: none;
}

@media (prefers-reduced-motion: reduce) {
  *,
  *::before,
  *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}

/* ---------- App chrome: top nav + filter bar, sticky together ---------- */

.app-chrome {
  position: sticky;
  top: 0;
  z-index: 100;
}

.top-nav {
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.05);
}

.nav-container {
  max-width: 1600px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  padding: 0 1.5rem;
  height: 70px;
}

/* Tabs take the space left between the logo and the controls and scroll
   sideways if it runs out, so the language and profile controls stay visible. */
.nav-container > .nav-tabs {
  margin-left: auto;
  margin-right: 1rem;
  min-width: 0;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
}

.nav-container > .language-switcher {
  margin-right: 1rem;
}

.nav-container > .language-switcher,
.nav-container > .profile-menu {
  flex-shrink: 0;
}

.logo {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  margin-right: 1.5rem;
}

.logo h1 {
  font-size: 1.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
  line-height: 1.2;
  white-space: nowrap;
}

.subtitle {
  font-size: 0.75rem;
  color: #64748b;
  font-weight: 400;
  white-space: nowrap;
}

.nav-tabs {
  display: flex;
  gap: 0.25rem;
}

.nav-tabs a {
  white-space: nowrap;
  padding: 0.625rem 0.75rem;
  color: #64748b;
  text-decoration: none;
  font-weight: 500;
  font-size: 0.938rem;
  border-radius: 6px;
  transition: all 0.2s ease;
  position: relative;
}

.nav-tabs a:hover {
  color: #0f172a;
  background: #f1f5f9;
}

.nav-tabs a.active {
  color: #2563eb;
  background: #eff6ff;
}

.nav-tabs a.active::after {
  content: '';
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  height: 2px;
  background: #2563eb;
}

.main-content {
  flex: 1;
  max-width: 1600px;
  width: 100%;
  min-width: 0;
  margin: 0 auto;
  padding: 1.5rem;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  font-size: 1.875rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.375rem;
  letter-spacing: -0.025em;
}

.page-header p {
  color: #64748b;
  font-size: 0.938rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(280px, 100%), 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.stat-card {
  background: white;
  padding: 1.25rem;
  border-radius: 10px;
  border: 1px solid #e2e8f0;
  transition: all 0.2s ease;
}

.stat-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.06);
}

.stat-label {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 0.625rem;
}

.stat-value {
  font-size: 2.25rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.stat-card.warning .stat-value {
  color: #ea580c;
}

.stat-card.success .stat-value {
  color: #059669;
}

.stat-card.danger .stat-value {
  color: #dc2626;
}

.stat-card.info .stat-value {
  color: #2563eb;
}

.card {
  background: white;
  border-radius: 10px;
  padding: 1.25rem;
  border: 1px solid #e2e8f0;
  margin-bottom: 1.25rem;
  min-width: 0;
}

.card-header {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
  padding-bottom: 0.875rem;
  border-bottom: 1px solid #e2e8f0;
}

.card-title {
  font-size: 1.125rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

/* Wide tables scroll inside their card, never the page. */
.table-container {
  max-width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

table {
  width: 100%;
  border-collapse: collapse;
}

thead {
  background: #f8fafc;
  border-top: 1px solid #e2e8f0;
  border-bottom: 1px solid #e2e8f0;
}

th {
  text-align: left;
  padding: 0.5rem 0.75rem;
  font-weight: 600;
  color: #475569;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

td {
  padding: 0.5rem 0.75rem;
  border-top: 1px solid #f1f5f9;
  color: #334155;
  font-size: 0.875rem;
}

tbody tr {
  transition: background-color 0.15s ease;
}

tbody tr:hover {
  background: #f8fafc;
}

.badge {
  display: inline-block;
  padding: 0.313rem 0.75rem;
  border-radius: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.badge.success {
  background: #d1fae5;
  color: #065f46;
}

.badge.warning {
  background: #fed7aa;
  color: #92400e;
}

.badge.danger {
  background: #fecaca;
  color: #991b1b;
}

.badge.info {
  background: #dbeafe;
  color: #1e40af;
}

.badge.increasing {
  background: #d1fae5;
  color: #065f46;
}

.badge.decreasing {
  background: #fecaca;
  color: #991b1b;
}

.badge.stable {
  background: #e0e7ff;
  color: #3730a3;
}

.badge.high {
  background: #fecaca;
  color: #991b1b;
}

.badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.badge.low {
  background: #dbeafe;
  color: #1e40af;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: #64748b;
  font-size: 0.938rem;
}

.error {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
  font-size: 0.938rem;
}

/* ---------- Responsive: breakpoints 1024px and 640px (DESIGN.md) ---------- */

/* Header only: seven tabs, the logo and both controls need about 1270px in one
   row. Below that the tabs get their own full-width row (scrolling sideways if
   needed) instead of being clipped. Interim until the sidebar layout lands. */
@media (max-width: 1280px) {
  .nav-container {
    flex-wrap: wrap;
    height: auto;
    padding: 0.75rem 1.5rem 0;
    gap: 0.5rem 0.75rem;
  }

  .logo {
    flex-shrink: 1;
    margin-right: auto;
    min-width: 0;
  }

  .nav-container > .language-switcher {
    margin-right: 0;
  }

  /* Tabs move to their own full-width row and scroll sideways if needed. */
  .nav-container > .nav-tabs {
    order: 3;
    flex: 1 1 100%;
    margin: 0;
    overflow-x: auto;
    overflow-y: hidden;
    scrollbar-width: thin;
    padding-bottom: 0.5rem;
  }

  .nav-tabs a {
    padding: 0.5rem 0.875rem;
    font-size: 0.875rem;
  }

  .nav-tabs a.active::after {
    display: none;
  }
}

@media (max-width: 1024px) {
  /* Stacked header + filters would eat the viewport on tablets: let it scroll away. */
  .app-chrome {
    position: static;
  }

  .nav-container {
    padding: 0.75rem 1.25rem 0;
  }

  .main-content {
    padding: 1.25rem;
  }
}

@media (max-width: 640px) {
  .nav-container {
    padding: 0.625rem 1rem 0;
  }

  .logo h1 {
    min-width: 0;
    font-size: 1.125rem;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .subtitle {
    display: none;
  }

  .main-content {
    padding: 1rem;
  }

  .page-header h2 {
    font-size: 1.5rem;
  }

  .stats-grid {
    grid-template-columns: minmax(0, 1fr);
    gap: 0.75rem;
  }

  .stat-value {
    font-size: 1.75rem;
  }

  .card {
    padding: 1rem;
  }
}
</style>

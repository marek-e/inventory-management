<template>
  <div class="app" :class="{ 'sidebar-collapsed': collapsed }">
    <a class="skip-link" href="#main-content">{{ t('nav.skipToContent') }}</a>

    <AppSidebar @show-profile-details="showProfileDetails = true" @show-tasks="showTasks = true" />
    <div class="content-column">
      <AppToolbar />
      <main id="main-content" class="main-content" tabindex="-1">
        <div class="main-inner">
          <router-view />
        </div>
      </main>
    </div>

    <ProfileDetailsModal :is-open="showProfileDetails" @close="showProfileDetails = false" />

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
import { useRoute } from 'vue-router'
import { api, describeApiError, isAbortError } from './api'
import { useAuth } from './composables/useAuth'
import { useI18n } from './composables/useI18n'
import ProfileDetailsModal from './components/ProfileDetailsModal.vue'
import TasksModal from './components/TasksModal.vue'
import AppSidebar from './components/AppSidebar.vue'
import AppToolbar from './components/AppToolbar.vue'
import { useSidebar } from './composables/useSidebar'

export default {
  name: 'App',
  components: {
    AppSidebar,
    AppToolbar,
    ProfileDetailsModal,
    TasksModal,
  },
  setup() {
    const { currentUser, isMockTask, toggleMockTask, removeMockTask } = useAuth()
    const { t, currentLocale } = useI18n()
    const route = useRoute()
    const { collapsed, closeDrawer } = useSidebar()

    const showProfileDetails = ref(false)
    const showTasks = ref(false)
    const apiTasks = ref([])
    // describeApiError() result; translated in a computed so it follows the locale.
    const tasksLoadFailure = shallowRef(null)

    // Opening a modal closes the mobile drawer
    watch([showProfileDetails, showTasks], ([profile, tasksOpen]) => {
      if (profile || tasksOpen) closeDrawer()
    })

    // Keep <html lang> and the document title in step with locale and route.
    watch(
      currentLocale,
      (locale) => {
        document.documentElement.lang = locale
      },
      { immediate: true }
    )

    watch(
      [() => route.meta && route.meta.navKey, currentLocale],
      ([navKey]) => {
        const app = t('nav.companyName')
        document.title = navKey ? `${t(navKey)} | ${app}` : app
      },
      { immediate: true }
    )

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
        apiTasks.value = apiTasks.value.filter((task) => task.id !== taskId)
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
        apiTasks.value = apiTasks.value.map((task) => (task.id === taskId ? updatedTask : task))
      } catch (err) {
        console.error('Failed to toggle task:', err)
        throw err
      }
    }

    onMounted(loadTasks)

    return {
      t,
      collapsed,
      showProfileDetails,
      showTasks,
      tasks,
      tasksLoadError,
      loadTasks,
      addTask,
      deleteTask,
      toggleTask,
    }
  },
}
</script>

<style>
html {
  -webkit-text-size-adjust: 100%;
  text-size-adjust: 100%;
}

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

/* Programmatic focus targets (main landmark, dialog panels) need no ring. */
[tabindex='-1']:focus:not(:focus-visible) {
  outline: none;
}

.skip-link {
  position: absolute;
  top: var(--space-2);
  left: var(--space-2);
  z-index: var(--z-popover);
  padding: var(--space-2) var(--space-4);
  background: var(--color-accent);
  color: var(--color-on-accent);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  text-decoration: none;
  transform: translateY(-200%);
}

.skip-link:focus {
  transform: none;
}

.skip-link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}
</style>

<style scoped>
.app {
  display: grid;
  grid-template-columns: var(--sidebar-width) minmax(0, 1fr);
  min-height: 100vh;
  transition: grid-template-columns var(--duration) var(--ease);
}

.app.sidebar-collapsed {
  grid-template-columns: var(--sidebar-width-collapsed) minmax(0, 1fr);
}

.content-column {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.main-content {
  flex: 1;
  min-width: 0;
  padding: var(--content-padding);
}

.main-inner {
  max-width: var(--content-max-width);
  margin: 0 auto;
  min-width: 0;
}

@media (max-width: 1024px) {
  .app,
  .app.sidebar-collapsed {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .main-content {
    padding: var(--space-4);
  }
}
</style>

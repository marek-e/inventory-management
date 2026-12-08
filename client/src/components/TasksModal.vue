<template>
  <BaseModal :open="isOpen" :title="t('tasks.title')" wide @close="close">
    <!-- Add Task Form -->
    <form class="task-form" novalidate @submit.prevent="handleAddTask">
      <div class="form-row">
        <div class="form-group form-group-title">
          <label for="task-title">{{ t('tasks.taskTitle') }}</label>
          <input
            id="task-title"
            ref="titleInput"
            v-model="newTask.title"
            type="text"
            :maxlength="TITLE_MAX"
            :placeholder="t('tasks.taskTitlePlaceholder')"
            class="task-input"
            aria-describedby="task-title-hint"
            autocomplete="off"
            data-autofocus
          />
          <span id="task-title-hint" class="field-hint">
            {{ t('tasks.titleLength', { count: newTask.title.length, max: TITLE_MAX }) }}
          </span>
        </div>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label for="task-priority">{{ t('tasks.priority') }}</label>
          <select
            id="task-priority"
            v-model="newTask.priority"
            class="task-select"
          >
            <option value="high">{{ t('priority.high') }}</option>
            <option value="medium">{{ t('priority.medium') }}</option>
            <option value="low">{{ t('priority.low') }}</option>
          </select>
        </div>

        <div class="form-group">
          <label for="task-due-date">{{ t('tasks.dueDate') }}</label>
          <input
            id="task-due-date"
            v-model="newTask.dueDate"
            type="date"
            class="task-input"
          />
        </div>

        <div class="form-group-btn">
          <button type="submit" class="btn btn-primary" :disabled="!canSubmit || saving">
            {{ saving ? t('tasks.adding') : t('tasks.addTask') }}
          </button>
        </div>
      </div>

      <div v-if="formError" class="error-message" role="alert">{{ formError }}</div>
    </form>

    <div class="tasks-divider"></div>

    <div v-if="loadError" class="error-message list-error load-error" role="alert">
      <span>{{ loadError }}</span>
      <button
        v-if="onRetryLoad"
        type="button"
        class="btn btn-secondary"
        :disabled="retrying"
        @click="handleRetryLoad"
      >
        {{ retrying ? t('common.loading') : t('common.retry') }}
      </button>
    </div>

    <div v-if="actionError" class="error-message list-error" role="alert">{{ actionError }}</div>

    <!-- Tasks List -->
    <div v-if="sortedTasks.length === 0" class="no-tasks">
      {{ t('tasks.noTasks') }}
    </div>

    <ul v-else class="tasks-list" :aria-label="t('tasks.listLabel')">
      <li
        v-for="task in sortedTasks"
        :key="task.id"
        class="task-item"
        :class="[`priority-${task.priority}`, { completed: task.status === 'completed' }]"
      >
        <div class="task-header">
          <label class="task-check-title">
            <input
              :id="`task-check-${task.id}`"
              type="checkbox"
              class="task-checkbox"
              :checked="task.status === 'completed'"
              :disabled="busyIds.has(task.id)"
              @change="handleToggle(task, $event)"
            />
            <span class="task-title">{{ task.title }}</span>
          </label>
          <button
            type="button"
            class="task-delete-btn"
            :aria-label="t('tasks.deleteTask', { title: task.title })"
            :title="t('tasks.delete')"
            :disabled="busyIds.has(task.id)"
            @click="handleDelete(task)"
          >
            <Trash2 class="icon-sm" aria-hidden="true" />
          </button>
        </div>

        <div class="task-footer">
          <span class="priority-badge" :class="task.priority">
            <span class="visually-hidden">{{ t('tasks.priority') }}: </span>{{ translatePriority(task.priority) }}
          </span>
          <div class="task-due-date">
            <CalendarDays class="icon-sm" aria-hidden="true" />
            <span class="visually-hidden">{{ t('tasks.dueDate') }}: </span>
            <time :datetime="task.dueDate">{{ formatDueDate(task.dueDate) }}</time>
          </div>
          <span class="status-badge" :class="getStatusClass(task.dueDate, task.status)">
            {{ getStatusText(task.dueDate, task.status) }}
          </span>
        </div>
      </li>
    </ul>

    <template #footer>
      <button type="button" class="btn btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick } from 'vue'
import { Trash2, CalendarDays } from '@lucide/vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { describeApiError } from '../api'
import { formatDate, daysFromToday, parseLocalDate, DATE_SHORT } from '../utils/date'

const TITLE_MAX = 200
const DATE_MONTH_DAY = { month: 'short', day: 'numeric' }

// The parent's @add-task / @delete-task / @toggle-task listeners arrive as
// onX props so the modal can await them: the form is cleared only after a
// successful save, and a rejected promise is shown as an inline error.
const props = defineProps({
  isOpen: {
    type: Boolean,
    required: true
  },
  tasks: {
    type: Array,
    default: () => []
  },
  // Already-translated message when the initial task load failed.
  loadError: { type: String, default: '' },
  onRetryLoad: { type: Function, default: null },
  onAddTask: { type: Function, default: null },
  onDeleteTask: { type: Function, default: null },
  onToggleTask: { type: Function, default: null }
})

const emit = defineEmits(['close'])

const { t, currentLocale } = useI18n()

const emptyTask = () => ({ title: '', priority: 'medium', dueDate: '' })
const newTask = ref(emptyTask())
const titleInput = ref(null)
const saving = ref(false)
const formError = ref('')
const actionError = ref('')
const busyIds = reactive(new Set())
const retrying = ref(false)

// Tasks arrive newest first; keep that order.
const sortedTasks = computed(() => [...props.tasks])

const canSubmit = computed(() =>
  newTask.value.title.trim().length > 0 && parseLocalDate(newTask.value.dueDate) !== null
)

watch(() => props.isOpen, (open) => {
  if (!open) {
    formError.value = ''
    actionError.value = ''
  }
})

const close = () => {
  emit('close')
}

const errorMessage = (err) => {
  const { key, params } = describeApiError(err)
  return t(key, params)
}

// Calls a parent handler and waits for it when it returns a promise.
const callHandler = async (handler, ...args) => {
  if (typeof handler !== 'function') return
  await handler(...args)
}

const handleAddTask = async () => {
  if (!canSubmit.value || saving.value) return
  saving.value = true
  formError.value = ''
  try {
    await callHandler(props.onAddTask, {
      title: newTask.value.title.trim().slice(0, TITLE_MAX),
      priority: newTask.value.priority,
      dueDate: newTask.value.dueDate
    })
    newTask.value = emptyTask()
    await nextTick()
    titleInput.value?.focus()
  } catch (err) {
    formError.value = errorMessage(err)
  } finally {
    saving.value = false
  }
}

// The parent owns the load error: on failure it sets loadError again.
const handleRetryLoad = async () => {
  if (retrying.value) return
  retrying.value = true
  try {
    await callHandler(props.onRetryLoad)
  } catch (err) {
    console.error('Retrying task load failed:', err)
  } finally {
    retrying.value = false
  }
}

const handleToggle = async (task, event) => {
  if (busyIds.has(task.id)) return
  busyIds.add(task.id)
  actionError.value = ''
  try {
    await callHandler(props.onToggleTask, task.id)
  } catch (err) {
    // Put the checkbox back: the task's status did not change.
    if (event?.target) event.target.checked = task.status === 'completed'
    actionError.value = errorMessage(err)
  } finally {
    busyIds.delete(task.id)
  }
}

const handleDelete = async (task) => {
  if (busyIds.has(task.id)) return
  const index = sortedTasks.value.findIndex((item) => item.id === task.id)
  busyIds.add(task.id)
  actionError.value = ''
  try {
    await callHandler(props.onDeleteTask, task.id)
    // The focused delete button is gone: move focus to the neighbouring task, or the form.
    await nextTick()
    const remaining = sortedTasks.value
    const next = remaining[Math.min(index, remaining.length - 1)]
    const target = next ? document.getElementById(`task-check-${next.id}`) : null
    ;(target || titleInput.value)?.focus()
  } catch (err) {
    actionError.value = errorMessage(err)
  } finally {
    busyIds.delete(task.id)
  }
}

const formatDueDate = (dateString) => {
  const days = daysFromToday(dateString)
  if (days === null) return t('common.notAvailable')
  if (days === 0) return t('tasks.due.today')
  if (days === 1) return t('tasks.due.tomorrow')
  if (days === -1) return t('tasks.due.yesterday')
  if (days < 0) return t('tasks.due.daysAgo', { count: Math.abs(days) })
  if (days < 7) return t('tasks.due.inDays', { count: days })

  const date = parseLocalDate(dateString)
  const sameYear = date.getFullYear() === new Date().getFullYear()
  return formatDate(date, currentLocale.value, sameYear ? DATE_MONTH_DAY : DATE_SHORT)
}

const getStatusClass = (dueDate, status) => {
  if (status === 'completed') return 'completed'
  const days = daysFromToday(dueDate)
  if (days === null) return 'upcoming'
  if (days < 0) return 'overdue'
  if (days <= 1) return 'urgent'
  return 'upcoming'
}

const STATUS_KEYS = {
  completed: 'tasks.status.completed',
  overdue: 'tasks.status.overdue',
  urgent: 'tasks.status.dueSoon',
  upcoming: 'tasks.status.upcoming'
}

const getStatusText = (dueDate, status) => t(STATUS_KEYS[getStatusClass(dueDate, status)])

const translatePriority = (priority) => {
  const key = `priority.${priority}`
  const label = t(key)
  return label === key ? priority : label
}
</script>

<style scoped>
/* Task Form */
.task-form {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
  padding: var(--space-4);
  background: var(--color-surface-subtle);
  border-radius: var(--radius-lg);
}

.form-row {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-4);
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  flex: 1;
  min-width: 0;
}

.form-group-title {
  flex-basis: 100%;
}

.field-hint {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  align-self: flex-end;
}

.form-group-btn {
  display: flex;
  align-items: flex-end;
}

label {
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
}

.task-input,
.task-select {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  height: var(--control-height);
  padding: 0 var(--space-3);
  background-color: var(--color-surface);
  color: var(--color-text);
  border: 1px solid var(--color-border-control);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  font-family: inherit;
  transition: box-shadow var(--duration-fast) var(--ease);
}

.task-input::placeholder {
  color: var(--color-text-subtle);
}

.task-input:focus-visible,
.task-select:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.task-select {
  cursor: pointer;
  padding-right: var(--space-8);
}

.tasks-divider {
  height: 1px;
  background: var(--color-border);
  margin: var(--space-6) 0;
}

.no-tasks {
  text-align: center;
  padding: var(--space-12) var(--space-4);
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.error-message {
  margin-top: var(--space-4);
  padding: var(--space-3) var(--space-4);
  background: var(--color-danger-bg);
  border: 1px solid var(--color-danger);
  border-radius: var(--radius-md);
  color: var(--color-danger-text);
  font-size: var(--text-sm);
  overflow-wrap: anywhere;
}

.list-error {
  margin: 0 0 var(--space-4);
}

.load-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
}

.tasks-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}

.task-item {
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-lg);
  padding: var(--space-3) var(--space-4);
  transition: border-color var(--duration-fast) var(--ease), box-shadow var(--duration-fast) var(--ease);
}

.task-item:hover {
  border-color: var(--color-border-strong);
  box-shadow: var(--shadow-xs);
}

.task-item.completed {
  background: var(--color-surface-subtle);
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: var(--space-3);
  gap: var(--space-4);
}

.task-check-title {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  flex: 1;
  min-width: 0;
  cursor: pointer;
  font-size: inherit;
  font-weight: inherit;
  color: inherit;
}

.task-checkbox {
  width: var(--icon-size);
  height: var(--icon-size);
  margin: 0;
  cursor: pointer;
  accent-color: var(--color-accent);
  flex-shrink: 0;
  border-radius: var(--radius-sm);
}

.task-checkbox:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.task-title {
  flex: 1;
  min-width: 0;
  user-select: none;
  color: var(--color-text);
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  line-height: var(--leading-tight);
  overflow-wrap: anywhere;
}

.task-item.completed .task-title {
  text-decoration: line-through;
  color: var(--color-text-muted);
}

.task-delete-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: var(--control-height-sm);
  height: var(--control-height-sm);
  padding: 0;
  background-color: transparent;
  color: var(--color-text-muted);
  border: none;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color var(--duration-fast) var(--ease), color var(--duration-fast) var(--ease);
}

.task-delete-btn:hover:not(:disabled) {
  background-color: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.task-delete-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.task-delete-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.icon-sm {
  width: var(--icon-size-sm);
  height: var(--icon-size-sm);
}

.task-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-2) var(--space-3);
}

.priority-badge,
.status-badge {
  padding: var(--space-0-5) var(--space-2);
  border-radius: var(--radius-full);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
}

.priority-badge {
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.priority-badge.high,
.status-badge.overdue {
  background-color: var(--color-danger-bg);
  color: var(--color-danger-text);
}

.priority-badge.medium,
.status-badge.urgent {
  background-color: var(--color-warning-bg);
  color: var(--color-warning-text);
}

.priority-badge.low,
.status-badge.upcoming {
  background-color: var(--color-info-bg);
  color: var(--color-info-text);
}

.status-badge.completed {
  background-color: var(--color-success-bg);
  color: var(--color-success-text);
}

.task-due-date {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.status-badge {
  margin-left: auto;
}

.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  padding: 0;
  margin: -1px;
  overflow: hidden;
  clip: rect(0, 0, 0, 0);
  white-space: nowrap;
  border: 0;
}

@media (max-width: 640px) {
  .form-group,
  .form-group-btn {
    flex-basis: 100%;
  }

  .form-group-btn .btn {
    width: 100%;
  }
}
</style>

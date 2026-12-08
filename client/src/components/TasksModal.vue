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
          <button type="submit" class="task-add-btn" :disabled="!canSubmit || saving">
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
        class="btn-secondary retry-btn"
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
            <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true" focusable="false">
              <path d="M18 6 6 18M6 6l12 12" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
          </button>
        </div>

        <div class="task-footer">
          <span class="priority-badge" :class="task.priority">
            <span class="visually-hidden">{{ t('tasks.priority') }}: </span>{{ translatePriority(task.priority) }}
          </span>
          <div class="task-due-date">
            <svg width="14" height="14" viewBox="0 0 14 14" fill="none" aria-hidden="true" focusable="false">
              <rect x="2" y="3" width="10" height="9" rx="1" stroke="currentColor" stroke-width="1.2"/>
              <path d="M4.5 1.5V4.5M9.5 1.5V4.5M2 6H12" stroke="currentColor" stroke-width="1.2" stroke-linecap="round"/>
            </svg>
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
      <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick } from 'vue'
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
.btn-secondary {
  padding: 0.75rem 1.5rem;
  background: #f1f5f9;
  color: #475569;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
}

.btn-secondary:hover {
  background: #e2e8f0;
}

/* Task Form */
.task-form {
  background: #f8fafc;
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.form-row {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem;
  margin-bottom: 1rem;
}

.form-row:last-child {
  margin-bottom: 0;
}

.form-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  flex: 1 1 160px;
  min-width: 0;
}

.form-group-title {
  flex-basis: 100%;
}

.field-hint {
  font-size: 0.75rem;
  color: #64748b;
  align-self: flex-end;
}

.form-group-btn {
  display: flex;
  align-items: flex-end;
}

label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #475569;
}

.task-input,
.task-select {
  width: 100%;
  min-width: 0;
  box-sizing: border-box;
  padding: 0.75rem;
  border: 2px solid #e2e8f0;
  border-radius: 8px;
  font-size: 0.95rem;
  transition: border-color 0.2s ease;
  font-family: inherit;
}

.task-input:focus-visible,
.task-select:focus-visible {
  outline: 2px solid #667eea;
  outline-offset: 1px;
  border-color: #667eea;
}

.task-select {
  cursor: pointer;
  background: white;
}

.task-add-btn {
  padding: 0.75rem 1.75rem;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  border-radius: 8px;
  font-weight: 600;
  cursor: pointer;
  transition: transform 0.2s ease, opacity 0.2s ease;
  white-space: nowrap;
  height: fit-content;
}

.task-add-btn:hover:not(:disabled) {
  transform: translateY(-2px);
}

.task-add-btn:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.task-add-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.tasks-divider {
  height: 1px;
  background: #e2e8f0;
  margin: 2rem 0;
}

.no-tasks {
  text-align: center;
  padding: 3rem;
  color: #64748b;
  font-size: 1.1rem;
  font-style: italic;
}

.error-message {
  margin-top: 1rem;
  padding: 0.75rem 1rem;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  color: #991b1b;
  font-size: 0.875rem;
  overflow-wrap: anywhere;
}

.list-error {
  margin: 0 0 1rem;
}

.load-error {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.retry-btn {
  padding: 0.5rem 1rem;
}

.retry-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.tasks-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.task-item {
  background: white;
  border: 2px solid #e2e8f0;
  border-radius: 10px;
  padding: 1rem 1.25rem;
  transition: all 0.2s ease;
}

.task-item:hover {
  border-color: #cbd5e1;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.task-item.priority-high {
  border-left: 4px solid #dc2626;
}

.task-item.priority-medium {
  border-left: 4px solid #f59e0b;
}

.task-item.priority-low {
  border-left: 4px solid #2563eb;
}

.task-item.completed {
  background: #f8fafc;
}

.task-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.75rem;
  gap: 1rem;
}

.task-check-title {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  flex: 1;
  min-width: 0;
  cursor: pointer;
  font-size: inherit;
  font-weight: inherit;
  color: inherit;
}

.task-checkbox {
  width: 20px;
  height: 20px;
  margin: 0.1rem 0 0;
  cursor: pointer;
  accent-color: #667eea;
  flex-shrink: 0;
}

.task-title {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
  user-select: none;
  color: #0f172a;
  font-size: 1rem;
  font-weight: 600;
  line-height: 1.4;
}

.task-item.completed .task-title {
  text-decoration: line-through;
  color: #64748b;
}

.task-delete-btn {
  width: 32px;
  height: 32px;
  background: transparent;
  color: #64748b;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: background-color 0.2s ease, color 0.2s ease, border-color 0.2s ease;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  flex-shrink: 0;
}

.task-delete-btn:hover:not(:disabled) {
  background: #fef2f2;
  border-color: #fecaca;
  color: #b91c1c;
}

.task-delete-btn:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.task-delete-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.task-footer {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
}

.priority-badge {
  font-size: 0.688rem;
  font-weight: 600;
  text-transform: uppercase;
  padding: 0.25rem 0.625rem;
  border-radius: 4px;
  letter-spacing: 0.025em;
}

.priority-badge.high {
  background: #fecaca;
  color: #991b1b;
}

.priority-badge.medium {
  background: #fed7aa;
  color: #92400e;
}

.priority-badge.low {
  background: #dbeafe;
  color: #1e40af;
}

.task-due-date {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.task-due-date svg {
  color: #64748b;
}

.status-badge {
  font-size: 0.75rem;
  font-weight: 600;
  padding: 0.25rem 0.625rem;
  border-radius: 4px;
  margin-left: auto;
}

.status-badge.overdue {
  background: #fecaca;
  color: #991b1b;
}

.status-badge.urgent {
  background: #fed7aa;
  color: #92400e;
}

.status-badge.upcoming {
  background: #dbeafe;
  color: #1e40af;
}

.status-badge.completed {
  background: #d1fae5;
  color: #065f46;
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

@media (max-width: 479px) {
  .task-form {
    padding: 1rem;
  }

  .form-group,
  .form-group-btn {
    flex-basis: 100%;
  }

  .task-add-btn {
    width: 100%;
  }

  .task-item {
    padding: 0.875rem 1rem;
  }

  .tasks-divider {
    margin: 1.5rem 0;
  }

  .no-tasks {
    padding: 2rem 1rem;
  }
}
</style>

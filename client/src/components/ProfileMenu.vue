<template>
  <div
    ref="rootRef"
    class="profile-menu"
    @keydown="onKeydown"
    @focusout="onFocusout"
  >
    <button
      ref="triggerRef"
      type="button"
      class="profile-button"
      :class="{ collapsed }"
      :aria-expanded="isOpen ? 'true' : 'false'"
      aria-controls="profile-popover"
      :aria-label="t('profile.buttonLabel', { name: currentUser.name })"
      :title="collapsed ? currentUser.name : undefined"
      @click="toggle"
    >
      <span class="avatar" aria-hidden="true">{{ getInitials(currentUser.name) }}</span>
      <template v-if="!collapsed">
        <span class="profile-name">{{ currentUser.name }}</span>
        <ChevronsUpDown class="icon-sm chevron" aria-hidden="true" />
      </template>
    </button>

    <div
      v-show="isOpen"
      id="profile-popover"
      class="popover"
      role="group"
      :aria-label="t('profile.menuLabel')"
    >
      <div class="popover-header">
        <div class="avatar-large" aria-hidden="true">
          {{ getInitials(currentUser.name) }}
        </div>
        <div class="user-info">
          <div class="user-name">{{ currentUser.name }}</div>
          <div class="user-email">{{ currentUser.email }}</div>
        </div>
      </div>

      <button type="button" class="popover-item" @click="showProfileDetails">
        <User class="icon-sm" aria-hidden="true" />
        {{ t('profile.profileDetails') }}
      </button>

      <button type="button" class="popover-item" @click="showTasks">
        <ListTodo class="icon-sm" aria-hidden="true" />
        {{ t('profile.myTasks') }}
        <span v-if="pendingTaskCount > 0" class="task-badge">
          <span aria-hidden="true">{{ pendingTaskCount }}</span>
          <span class="sr-only">{{ t('profile.pendingTasks', { count: pendingTaskCount }) }}</span>
        </span>
      </button>

      <button type="button" class="popover-item logout" @click="handleLogout">
        <LogOut class="icon-sm" aria-hidden="true" />
        {{ t('profile.logout') }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { ChevronsUpDown, User, ListTodo, LogOut } from '@lucide/vue'
import { useAuth } from '../composables/useAuth'
import { useI18n } from '../composables/useI18n'
import { usePopover } from '../composables/usePopover'

const props = defineProps({
  // Tasks shown in the badge; App.vue passes the merged mock + API list.
  tasks: {
    type: Array,
    default: null
  },
  collapsed: { type: Boolean, default: false }
})
const emit = defineEmits(['show-profile-details', 'show-tasks'])

const { currentUser, logout, getInitials } = useAuth()
const { t } = useI18n()

const rootRef = ref(null)
const triggerRef = ref(null)
const { isOpen, toggle, close, onKeydown, onFocusout } = usePopover(rootRef, triggerRef)

const pendingTaskCount = computed(() => {
  const list = props.tasks || currentUser.value.tasks
  return list.filter(task => task.status === 'pending').length
})

// Close the popover and put focus on the trigger before opening a modal, so
// the modal returns focus to a button that is still on the page.
const showProfileDetails = () => {
  close({ returnFocus: true })
  emit('show-profile-details')
}

const showTasks = () => {
  close({ returnFocus: true })
  emit('show-tasks')
}

const handleLogout = () => {
  close({ returnFocus: true })
  logout()
}
</script>

<style scoped>
.profile-menu {
  position: relative;
}

.profile-button {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  width: 100%;
  padding: var(--space-1-5) var(--space-2);
  background: transparent;
  border: 1px solid transparent;
  border-radius: var(--radius-md);
  cursor: pointer;
  transition: background-color var(--duration-fast) var(--ease);
  color: var(--color-text);
}

.profile-button.collapsed {
  width: auto;
  padding: var(--space-1);
}

.profile-button:hover {
  background: var(--color-surface-hover);
}

.profile-button:focus-visible,
.popover-item:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.avatar {
  width: var(--avatar-sm);
  height: var(--avatar-sm);
  border-radius: var(--radius-full);
  background: var(--color-accent);
  color: var(--color-on-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-weight: var(--weight-semibold);
  font-size: var(--text-xs);
}

.profile-name {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  text-align: left;
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
}

.icon-sm {
  width: var(--icon-size-sm);
  height: var(--icon-size-sm);
  flex-shrink: 0;
  color: var(--color-text-muted);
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

.popover-header {
  display: flex;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-1);
}

.avatar-large {
  width: var(--avatar-lg);
  height: var(--avatar-lg);
  border-radius: var(--radius-full);
  background: var(--color-accent);
  color: var(--color-on-accent);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-weight: var(--weight-semibold);
  font-size: var(--text-sm);
}

.user-info {
  flex: 1;
  min-width: 0;
}

.user-name {
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.user-email {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.popover-item {
  width: 100%;
  display: flex;
  align-items: center;
  gap: var(--space-2);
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

.popover-item.logout,
.popover-item.logout .icon-sm {
  color: var(--color-danger-text);
}

.popover-item.logout:hover {
  background: var(--color-danger-bg);
}

.task-badge {
  margin-left: auto;
  background: var(--color-accent);
  color: var(--color-on-accent);
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  padding: var(--space-0-5) var(--space-2);
  border-radius: var(--radius-full);
  text-align: center;
}
</style>

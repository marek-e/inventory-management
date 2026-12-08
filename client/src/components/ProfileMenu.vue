<template>
  <div ref="root" class="profile-menu" @focusout="onFocusOut">
    <button
      ref="trigger"
      type="button"
      class="profile-button"
      :class="{ collapsed }"
      :aria-expanded="isDropdownOpen"
      aria-controls="profile-popover"
      :aria-label="collapsed ? currentUser.name : undefined"
      :title="collapsed ? currentUser.name : undefined"
      @click="toggleDropdown"
    >
      <span class="avatar" aria-hidden="true">{{ getInitials(currentUser.name) }}</span>
      <template v-if="!collapsed">
        <span class="profile-name">{{ currentUser.name }}</span>
        <ChevronsUpDown class="icon-sm chevron" aria-hidden="true" />
      </template>
    </button>
    <div v-if="isDropdownOpen" id="profile-popover" class="popover">
      <div class="popover-header">
        <div class="user-name">{{ currentUser.name }}</div>
        <div class="user-email">{{ currentUser.email }}</div>
      </div>
      <button type="button" class="popover-item" @click="showProfileDetails">
        <User class="icon-sm" aria-hidden="true" />
        {{ t('profile.profileDetails') }}
      </button>
      <button type="button" class="popover-item" @click="showTasks">
        <ListTodo class="icon-sm" aria-hidden="true" />
        {{ t('profile.myTasks') }}
        <span v-if="pendingTaskCount > 0" class="task-badge">{{ pendingTaskCount }}</span>
      </button>
      <button type="button" class="popover-item logout" @click="handleLogout">
        <LogOut class="icon-sm" aria-hidden="true" />
        {{ t('profile.logout') }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { ChevronsUpDown, User, ListTodo, LogOut } from '@lucide/vue'
import { useAuth } from '../composables/useAuth'
import { useI18n } from '../composables/useI18n'

defineProps({
  collapsed: { type: Boolean, default: false }
})

const { currentUser, logout, getInitials } = useAuth()
const { t } = useI18n()

const isDropdownOpen = ref(false)
const root = ref(null)
const trigger = ref(null)

const emit = defineEmits(['show-profile-details', 'show-tasks'])

const pendingTaskCount = computed(() => {
  return currentUser.value.tasks.filter(task => task.status === 'pending').length
})

const toggleDropdown = () => {
  isDropdownOpen.value = !isDropdownOpen.value
}

const close = (returnFocus) => {
  isDropdownOpen.value = false
  if (returnFocus && trigger.value) trigger.value.focus()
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

const showProfileDetails = () => {
  close(false)
  emit('show-profile-details')
}

const showTasks = () => {
  close(false)
  emit('show-tasks')
}

const handleLogout = () => {
  close(false)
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
  padding: var(--space-2) var(--space-3);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-1);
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
  min-width: var(--space-5);
  text-align: center;
}
</style>

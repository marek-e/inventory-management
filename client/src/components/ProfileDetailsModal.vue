<template>
  <BaseModal :open="isOpen" :title="t('profileDetails.title')" @close="close">
    <div class="profile-section">
      <div class="avatar-section">
        <div class="avatar-xl" aria-hidden="true">
          {{ getInitials(currentUser.name) }}
        </div>
        <h3 class="profile-name">{{ currentUser.name }}</h3>
        <p class="profile-job-title">{{ currentUser.jobTitle }}</p>
      </div>

      <dl class="info-grid">
        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.email') }}</dt>
          <dd class="info-value">{{ currentUser.email }}</dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.department') }}</dt>
          <dd class="info-value">{{ currentUser.department }}</dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.location') }}</dt>
          <dd class="info-value">{{ currentUser.location }}</dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.phone') }}</dt>
          <dd class="info-value">{{ currentUser.phone }}</dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.joinDate') }}</dt>
          <dd class="info-value">
            {{ formatDate(currentUser.joinDate, currentLocale, DATE_LONG, t('common.notAvailable')) }}
          </dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.employeeId') }}</dt>
          <dd class="info-value info-value-mono">CC-{{ String(currentUser.id).padStart(5, '0') }}</dd>
        </div>
      </dl>
    </div>

    <template #footer>
      <button type="button" class="btn btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import BaseModal from './BaseModal.vue'
import { useAuth } from '../composables/useAuth'
import { useI18n } from '../composables/useI18n'
import { formatDate } from '../utils/date'

const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { currentUser, getInitials } = useAuth()
const { t, currentLocale } = useI18n()

defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['close'])

const close = () => {
  emit('close')
}
</script>

<style scoped>
.profile-section {
  display: flex;
  flex-direction: column;
  gap: var(--space-6);
}

.avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-3);
  padding-bottom: var(--space-6);
  border-bottom: 1px solid var(--color-border);
}

.avatar-xl {
  display: flex;
  align-items: center;
  justify-content: center;
  width: var(--avatar-lg);
  height: var(--avatar-lg);
  border-radius: var(--radius-full);
  background-color: var(--color-accent);
  color: var(--color-on-accent);
  font-weight: var(--weight-semibold);
  font-size: var(--text-xl);
}

.profile-name {
  margin: 0;
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
}

.profile-job-title {
  margin: 0;
  font-size: var(--text-md);
  color: var(--color-text-muted);
}

.info-grid {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(var(--grid-min-stat), 1fr));
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
  min-width: 0;
}

.info-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--color-text-muted);
}

.info-value {
  margin: 0;
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  color: var(--color-text);
  overflow-wrap: anywhere;
}

.info-value-mono {
  font-family: var(--font-mono);
}
</style>

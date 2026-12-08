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
          <dd class="info-value">{{ formatDate(currentUser.joinDate, currentLocale, DATE_LONG, t('common.notAvailable')) }}</dd>
        </div>

        <div class="info-item">
          <dt class="info-label">{{ t('profileDetails.employeeId') }}</dt>
          <dd class="info-value">CC-{{ String(currentUser.id).padStart(5, '0') }}</dd>
        </div>
      </dl>
    </div>

    <template #footer>
      <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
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
    default: false
  }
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
  gap: 2rem;
}

.avatar-section {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.avatar-xl {
  width: 96px;
  height: 96px;
  border-radius: 50%;
  background: linear-gradient(135deg, #2563eb 0%, #1e40af 100%);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  font-size: 2rem;
  letter-spacing: 0.025em;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.2);
}

.profile-name {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}

.profile-job-title {
  font-size: 1rem;
  color: #64748b;
  margin: 0;
}

.info-grid {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(250px, 1fr));
  gap: 1.5rem;
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.info-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
}

.info-value {
  margin: 0;
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
}


.btn-secondary {
  padding: 0.625rem 1.25rem;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  font-weight: 500;
  font-size: 0.875rem;
  color: #334155;
  cursor: pointer;
  transition: all 0.15s ease;
  font-family: inherit;
}

.btn-secondary:hover {
  background: #e2e8f0;
  border-color: #cbd5e1;
}

</style>

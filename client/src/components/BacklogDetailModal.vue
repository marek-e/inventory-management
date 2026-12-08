<template>
  <BaseModal :open="isOpen && !!backlogItem" :title="t('modals.backlog.title')" @close="close">
    <div class="shortage-header">
      <div class="shortage-icon" aria-hidden="true">
        <svg width="48" height="48" viewBox="0 0 48 48" fill="none" focusable="false">
          <path d="M24 8L24 28M24 34L24 36" stroke="currentColor" stroke-width="3" stroke-linecap="round"/>
          <circle cx="24" cy="24" r="18" stroke="currentColor" stroke-width="3"/>
        </svg>
      </div>
      <div class="shortage-title-section">
        <h3 class="item-name">{{ translateProductName(backlogItem.item_name) }}</h3>
        <div class="item-sku">{{ t('modals.skuLabel', { sku: backlogItem.item_sku }) }}</div>
      </div>
      <span class="priority-badge" :class="backlogItem.priority">
        {{ t('modals.backlog.priorityBadge', { priority: translatePriority(backlogItem.priority) }) }}
      </span>
    </div>

    <div class="shortage-summary">
      <div class="summary-card danger">
        <div class="summary-label">{{ t('modals.backlog.shortageAmount') }}</div>
        <div class="summary-value">{{ t('modals.units', { count: shortage }) }}</div>
      </div>
      <div class="summary-card warning">
        <div class="summary-label">{{ t('modals.backlog.daysDelayed') }}</div>
        <div class="summary-value">{{ t('modals.days', { count: backlogItem.days_delayed }) }}</div>
      </div>
    </div>

    <dl class="info-grid">
      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.orderId') }}</dt>
        <dd class="info-value order-id">{{ backlogItem.order_id }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.itemSku') }}</dt>
        <dd class="info-value sku">{{ backlogItem.item_sku }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.quantityNeeded') }}</dt>
        <dd class="info-value">{{ t('modals.units', { count: backlogItem.quantity_needed }) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.quantityAvailable') }}</dt>
        <dd class="info-value">{{ t('modals.units', { count: backlogItem.quantity_available }) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.expectedDate') }}</dt>
        <dd class="info-value">{{ formatDate(backlogItem.expected_date, currentLocale, DATE_LONG, t('common.notAvailable')) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.status') }}</dt>
        <dd class="info-value">
          <span class="badge danger">{{ t('status.backordered') }}</span>
        </dd>
      </div>
    </dl>

    <template #footer>
      <button type="button" class="btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from 'vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { formatDate } from '../utils/date'

const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { t, currentLocale, translateProductName } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  backlogItem: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

const shortage = computed(() => {
  if (!props.backlogItem) return 0
  return Math.max(props.backlogItem.quantity_needed - props.backlogItem.quantity_available, 0)
})

const translatePriority = (priority) => {
  const key = `priority.${priority}`
  const label = t(key)
  return label === key ? priority : label
}

const close = () => {
  emit('close')
}
</script>

<style scoped>
.shortage-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 1.5rem;
}

.shortage-icon {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.shortage-title-section {
  flex: 1;
  min-width: 0;
}

.item-name {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 0.5rem 0;
}

.item-sku {
  font-size: 0.875rem;
  color: #64748b;
  font-family: 'Monaco', 'Courier New', monospace;
}

.priority-badge {
  padding: 0.5rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
  flex-shrink: 0;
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

.shortage-summary {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 1rem;
  margin-bottom: 2rem;
}

.summary-card {
  padding: 1.25rem;
  border-radius: 10px;
  border: 2px solid;
}

.summary-card.danger {
  border-color: #fecaca;
  background: #fef2f2;
}

.summary-card.warning {
  border-color: #fed7aa;
  background: #fffbeb;
}

.summary-label {
  font-size: 0.813rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: #64748b;
  margin-bottom: 0.5rem;
}

.summary-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: #0f172a;
}

.summary-card.danger .summary-value {
  color: #dc2626;
}

.summary-card.warning .summary-value {
  color: #b45309;
}

.info-grid {
  margin: 0;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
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
  overflow-wrap: anywhere;
  font-size: 0.938rem;
  color: #0f172a;
  font-weight: 500;
}

.info-value.order-id,
.info-value.sku {
  font-family: 'Monaco', 'Courier New', monospace;
  color: #2563eb;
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

@media (max-width: 479px) {
  .shortage-summary {
    grid-template-columns: 1fr;
  }

  .item-name {
    font-size: 1.25rem;
  }
}
</style>

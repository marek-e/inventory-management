<template>
  <BaseModal :open="isOpen && !!backlogItem" :title="t('modals.backlog.title')" @close="close">
    <div class="item-header">
      <div class="icon-tile danger" aria-hidden="true">
        <CircleAlert class="tile-icon" aria-hidden="true" />
      </div>
      <div class="item-title-section">
        <h3 class="item-name">{{ translateProductName(backlogItem.item_name) }}</h3>
        <div class="item-sku">{{ t('modals.skuLabel', { sku: backlogItem.item_sku }) }}</div>
      </div>
      <span class="badge" :class="backlogItem.priority">
        {{ t('modals.backlog.priorityBadge', { priority: translatePriority(backlogItem.priority) }) }}
      </span>
    </div>

    <div class="summary-grid">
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
        <dd class="info-value mono">{{ backlogItem.order_id }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.backlog.itemSku') }}</dt>
        <dd class="info-value mono">{{ backlogItem.item_sku }}</dd>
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
        <dd class="info-value">
          {{ formatDate(backlogItem.expected_date, currentLocale, DATE_LONG, t('common.notAvailable')) }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.status') }}</dt>
        <dd class="info-value">
          <span class="badge danger">{{ t('status.backordered') }}</span>
        </dd>
      </div>
    </dl>

    <template #footer>
      <button type="button" class="btn btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed } from 'vue'
import { CircleAlert } from '@lucide/vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { formatDate } from '../utils/date'

const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { t, currentLocale, translateProductName } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
  backlogItem: {
    type: Object,
    default: null,
  },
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
.icon-tile {
  width: var(--icon-tile);
  height: var(--icon-tile);
  border-radius: var(--radius-md);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  background: var(--color-info-bg);
  color: var(--color-info);
}

.icon-tile.success {
  background: var(--color-success-bg);
  color: var(--color-success);
}
.icon-tile.warning {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}
.icon-tile.danger {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.icon-tile .tile-icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.item-header {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
  margin-bottom: var(--space-6);
}

.item-title-section {
  flex: 1;
  min-width: 0;
}

.item-name {
  overflow-wrap: anywhere;
  margin: 0 0 var(--space-1) 0;
  font-size: var(--text-md);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.item-sku {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-family: var(--font-mono);
}

.info-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(var(--grid-min-stat), 1fr));
  gap: var(--space-6);
}

.info-item {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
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
  overflow-wrap: anywhere;
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: var(--weight-medium);
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-6);
}

.summary-card {
  padding: var(--space-4);
  border-radius: var(--radius-md);
  border: 1px solid var(--color-border);
  background: var(--color-surface-subtle);
}

.summary-card.info {
  background: var(--color-info-bg);
}
.summary-card.success {
  background: var(--color-success-bg);
}
.summary-card.warning {
  background: var(--color-warning-bg);
}
.summary-card.danger {
  background: var(--color-danger-bg);
}

.summary-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  color: var(--color-text-muted);
  margin-bottom: var(--space-1);
}

.summary-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
}

.summary-card.success .summary-value {
  color: var(--color-success-text);
}
.summary-card.warning .summary-value {
  color: var(--color-warning-text);
}
.summary-card.danger .summary-value {
  color: var(--color-danger-text);
}

.summary-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  margin-top: var(--space-1);
}

.info-grid {
  margin: 0;
}

.info-value.mono {
  font-family: var(--font-mono);
}

@media (max-width: 640px) {
  .summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

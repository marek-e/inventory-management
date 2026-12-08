<template>
  <BaseModal :open="isOpen && !!inventoryItem" :title="t('modals.inventory.title')" @close="close">
    <div class="item-header">
      <div class="icon-tile" :class="stockStatus" aria-hidden="true">
        <Package class="tile-icon" aria-hidden="true" />
      </div>
      <div class="item-title-section">
        <h3 class="item-name">{{ translateProductName(inventoryItem.name) }}</h3>
        <div class="item-sku">{{ t('modals.skuLabel', { sku: inventoryItem.sku }) }}</div>
      </div>
      <span :class="['badge', stockStatus]">
        {{ stockStatusLabel }}
      </span>
    </div>

    <div class="summary-grid">
      <div class="summary-card info">
        <div class="summary-label">{{ t('modals.inventory.quantityOnHand') }}</div>
        <div class="summary-value">{{ t('modals.units', { count: inventoryItem.quantity_on_hand }) }}</div>
      </div>
      <div class="summary-card" :class="stockStatus">
        <div class="summary-label">{{ t('modals.inventory.stockLevel') }}</div>
        <div class="summary-value">{{ stockPercentage }}%</div>
        <div class="summary-subtitle">{{ t('modals.inventory.vsReorderPoint') }}</div>
      </div>
    </div>

    <dl class="info-grid">
      <div class="info-item">
        <dt class="info-label">{{ t('modals.category') }}</dt>
        <dd class="info-value">{{ translateCategory(inventoryItem.category) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.warehouse') }}</dt>
        <dd class="info-value">
          {{ inventoryItem.warehouse ? translateWarehouse(inventoryItem.warehouse) : t('common.notAvailable') }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.location') }}</dt>
        <dd class="info-value">{{ inventoryItem.location || t('common.notAvailable') }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.reorderPoint') }}</dt>
        <dd class="info-value">{{ t('modals.units', { count: inventoryItem.reorder_point }) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.inventory.unitsRemaining') }}</dt>
        <dd class="info-value">
          <span :class="unitsAboveReorder <= 0 ? 'text-danger' : 'text-success'">
            {{ t('modals.units', { count: unitsAboveReorder }) }}
          </span>
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.inventory.unitCost') }}</dt>
        <dd class="info-value">{{ formatCurrencyWithDecimals(inventoryItem.unit_cost, currentCurrency, 2) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.inventory.totalValue') }}</dt>
        <dd class="info-value total-value">{{ formatCurrencyWithDecimals(totalValue, currentCurrency, 2) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.status') }}</dt>
        <dd class="info-value">
          <span :class="['badge', stockStatus]">{{ stockStatusLabel }}</span>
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
import { Package } from '@lucide/vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
  inventoryItem: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['close'])

const totalValue = computed(() => {
  if (!props.inventoryItem) return 0
  return props.inventoryItem.quantity_on_hand * props.inventoryItem.unit_cost
})

const stockPercentage = computed(() => {
  if (!props.inventoryItem || props.inventoryItem.reorder_point === 0) return 0
  return Math.round((props.inventoryItem.quantity_on_hand / props.inventoryItem.reorder_point) * 100)
})

const unitsAboveReorder = computed(() => {
  if (!props.inventoryItem) return 0
  return props.inventoryItem.quantity_on_hand - props.inventoryItem.reorder_point
})

// 'danger' (low stock) | 'warning' (adequate) | 'success' (in stock)
const stockStatus = computed(() => {
  const item = props.inventoryItem
  if (!item) return 'warning'
  if (item.quantity_on_hand <= item.reorder_point) return 'danger'
  if (item.quantity_on_hand <= item.reorder_point * 1.5) return 'warning'
  return 'success'
})

const STATUS_KEYS = { danger: 'status.lowStock', warning: 'status.adequate', success: 'status.inStock' }
const stockStatusLabel = computed(() => t(STATUS_KEYS[stockStatus.value]))

// "Circuit Boards" -> categories.circuitBoards
const translateCategory = (category) => {
  if (!category) return ''
  const words = String(category).split(/\s+/)
  const camel = words
    .map((w, i) => (i === 0 ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()))
    .join('')
  const key = `categories.${camel}`
  const label = t(key)
  return label === key ? category : label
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
  margin: 0;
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

@media (max-width: 640px) {
  .summary-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

.info-value.total-value {
  font-size: var(--text-md);
  color: var(--color-accent-text);
  font-weight: var(--weight-semibold);
}

.info-value .text-danger {
  color: var(--color-danger-text);
}

.info-value .text-success {
  color: var(--color-success-text);
}
</style>

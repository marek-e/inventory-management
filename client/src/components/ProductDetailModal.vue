<template>
  <BaseModal :open="isOpen && !!product" :title="t('modals.product.title')" @close="close">
    <div class="item-header">
      <div class="icon-tile" :class="stockBadgeClass" aria-hidden="true">
        <Package class="tile-icon" aria-hidden="true" />
      </div>
      <div class="item-title-section">
        <h3 class="item-name">{{ translateProductName(product.name) }}</h3>
        <div class="item-sku">{{ t('modals.skuLabel', { sku: product.sku }) }}</div>
      </div>
      <span :class="['badge', stockBadgeClass]">
        {{ stockLevelLabel }}
      </span>
    </div>

    <dl class="info-grid">
      <div class="info-item">
        <dt class="info-label">{{ t('modals.category') }}</dt>
        <dd class="info-value">{{ translateCategory(product.category) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.warehouse') }}</dt>
        <dd class="info-value">
          {{ isUnknown(product.warehouse) ? t('modals.unknown') : translateWarehouse(product.warehouse) }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.unitsOrdered') }}</dt>
        <dd class="info-value">{{ formatNumber(product.unitsOrdered) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.totalRevenue') }}</dt>
        <dd class="info-value">{{ formatCurrency(product.revenue, currentCurrency) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.currentStock') }}</dt>
        <dd class="info-value">
          {{
            product.quantityOnHand == null
              ? t('common.notAvailable')
              : t('modals.units', { count: product.quantityOnHand })
          }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.reorderPoint') }}</dt>
        <dd class="info-value">
          {{
            product.reorderPoint == null ? t('common.notAvailable') : t('modals.units', { count: product.reorderPoint })
          }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.firstOrderDate') }}</dt>
        <dd class="info-value">
          {{ formatDate(product.firstOrderDate, currentLocale, DATE_LONG, t('common.notAvailable')) }}
        </dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.stockStatus') }}</dt>
        <dd class="info-value">
          <span :class="['badge', stockBadgeClass]">{{ stockLevelLabel }}</span>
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
import { formatCurrency } from '../utils/currency'
import { formatDate } from '../utils/date'

const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
  product: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['close'])

const close = () => {
  emit('close')
}

// Dashboard sends English stock levels ('In Stock' | 'Low Stock' | 'Out of Stock' | 'Unknown').
const STOCK_LEVELS = {
  'In Stock': { key: 'status.inStock', badge: 'success' },
  'Low Stock': { key: 'status.lowStock', badge: 'warning' },
  'Out of Stock': { key: 'modals.outOfStock', badge: 'danger' },
  Unknown: { key: 'modals.unknown', badge: 'info' },
}

const stockLevelInfo = computed(() => STOCK_LEVELS[props.product?.stockLevel] || null)
const stockBadgeClass = computed(() => stockLevelInfo.value?.badge || 'info')
const stockLevelLabel = computed(() => {
  if (stockLevelInfo.value) return t(stockLevelInfo.value.key)
  return props.product?.stockLevel || t('modals.unknown')
})

const formatNumber = (value) => {
  const number = Number(value)
  if (!Number.isFinite(number)) return t('common.notAvailable')
  return number.toLocaleString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US')
}

// "Circuit Boards" -> categories.circuitBoards
const isUnknown = (value) => !value || value === 'Unknown'

const translateCategory = (category) => {
  if (isUnknown(category)) return t('modals.unknown')
  const words = String(category).split(/\s+/)
  const camel = words
    .map((w, i) => (i === 0 ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase()))
    .join('')
  const key = `categories.${camel}`
  const label = t(key)
  return label === key ? category : label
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
</style>

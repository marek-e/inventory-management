<template>
  <BaseModal :open="isOpen && !!product" :title="t('modals.product.title')" @close="close">
    <div class="product-header">
      <div class="product-icon" aria-hidden="true">
        <svg width="48" height="48" viewBox="0 0 48 48" fill="none" focusable="false">
          <rect x="8" y="12" width="32" height="28" rx="2" stroke="currentColor" stroke-width="2.5"/>
          <path d="M16 8V16M32 8V16M8 20H40" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"/>
        </svg>
      </div>
      <div class="product-title-section">
        <h3 class="product-name">{{ translateProductName(product.name) }}</h3>
        <div class="product-sku">{{ t('modals.skuLabel', { sku: product.sku }) }}</div>
      </div>
      <span class="stock-badge" :class="stockBadgeClass">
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
        <dd class="info-value">{{ isUnknown(product.warehouse) ? t('modals.unknown') : translateWarehouse(product.warehouse) }}</dd>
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
        <dd class="info-value">{{ product.quantityOnHand == null ? t('common.notAvailable') : t('modals.units', { count: product.quantityOnHand }) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.reorderPoint') }}</dt>
        <dd class="info-value">{{ product.reorderPoint == null ? t('common.notAvailable') : t('modals.units', { count: product.reorderPoint }) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.firstOrderDate') }}</dt>
        <dd class="info-value">{{ formatDate(product.firstOrderDate, currentLocale, DATE_LONG, t('common.notAvailable')) }}</dd>
      </div>

      <div class="info-item">
        <dt class="info-label">{{ t('modals.product.stockStatus') }}</dt>
        <dd class="info-value">
          <span :class="['badge', stockBadgeClass]">{{ stockLevelLabel }}</span>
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
import { formatCurrency } from '../utils/currency'
import { formatDate } from '../utils/date'

const DATE_LONG = { year: 'numeric', month: 'long', day: 'numeric' }

const { t, currentLocale, currentCurrency, translateProductName, translateWarehouse } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  product: {
    type: Object,
    default: null
  }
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
  'Unknown': { key: 'modals.unknown', badge: 'info' }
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
  const camel = words.map((w, i) => (i === 0 ? w.toLowerCase() : w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())).join('')
  const key = `categories.${camel}`
  const label = t(key)
  return label === key ? category : label
}
</script>

<style scoped>
.product-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 1.25rem;
  padding-bottom: 1.5rem;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 2rem;
}

.product-icon {
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  flex-shrink: 0;
}

.product-title-section {
  flex: 1;
  min-width: 0;
}

.product-name {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0 0 0.5rem 0;
}

.product-sku {
  font-size: 0.875rem;
  color: #64748b;
  font-family: 'Monaco', 'Courier New', monospace;
}

.stock-badge {
  padding: 0.5rem 1rem;
  border-radius: 6px;
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.025em;
  flex-shrink: 0;
}

.stock-badge.success {
  background: #d1fae5;
  color: #065f46;
}

.stock-badge.warning {
  background: #fed7aa;
  color: #92400e;
}

.stock-badge.danger {
  background: #fecaca;
  color: #991b1b;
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

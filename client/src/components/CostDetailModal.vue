<template>
  <BaseModal
    :open="isOpen && !!costData"
    :title="costData ? t('modals.cost.title', { month: translateMonth(costData.month) }) : ''"
    @close="close"
  >
    <div class="cost-summary">
      <div class="summary-card total">
        <div class="summary-label">{{ t('modals.cost.totalCosts') }}</div>
        <div class="summary-value">{{ formatCurrency(totalCosts, currentCurrency) }}</div>
      </div>
    </div>

    <ul class="cost-breakdown">
      <li v-for="item in breakdown" :key="item.key" class="cost-item" :class="item.key">
        <div class="cost-header">
          <div class="cost-icon" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" focusable="false">
              <path v-for="d in item.icon" :key="d" :d="d" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
            </svg>
          </div>
          <div class="cost-info">
            <div class="cost-name">{{ t(`modals.cost.${item.key}`) }}</div>
            <div class="cost-amount">{{ formatCurrency(item.amount, currentCurrency) }}</div>
          </div>
        </div>
        <div class="cost-percentage">{{ t('modals.cost.percentOfTotal', { percent: item.percent }) }}</div>
      </li>
    </ul>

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

const { t, currentCurrency } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false
  },
  costData: {
    type: Object,
    default: null
  }
})

const emit = defineEmits(['close'])

// Icon paths per cost type (drawn as stroked paths in a 24x24 box).
const ICONS = {
  procurement: ['M6 6H18A2 2 0 0 1 20 8V18A2 2 0 0 1 18 20H6A2 2 0 0 1 4 18V8A2 2 0 0 1 6 6Z', 'M8 6V4M16 6V4M4 10H20'],
  operational: ['M12 4A8 8 0 1 1 12 20A8 8 0 1 1 12 4Z', 'M12 8V12L15 15'],
  labor: ['M12 4A4 4 0 1 1 12 12A4 4 0 1 1 12 4Z', 'M6 20C6 16.6863 8.68629 14 12 14C15.3137 14 18 16.6863 18 20'],
  overhead: ['M3 12L5 10M5 10L12 3L19 10M5 10V20C5 20.5523 5.44772 21 6 21H9M19 10L21 12M19 10V20C19 20.5523 18.5523 21 18 21H15M9 21C9 21 9 18 9 16C9 14 10 14 12 14C14 14 15 14 15 16C15 18 15 21 15 21M9 21H15']
}
const COST_KEYS = ['procurement', 'operational', 'labor', 'overhead']

const amountOf = (key) => {
  const value = Number(props.costData?.[key])
  return Number.isFinite(value) ? value : 0
}

const totalCosts = computed(() => COST_KEYS.reduce((sum, key) => sum + amountOf(key), 0))

const breakdown = computed(() => COST_KEYS.map((key) => {
  const amount = amountOf(key)
  return {
    key,
    amount,
    icon: ICONS[key],
    percent: totalCosts.value === 0 ? '0.0' : ((amount / totalCosts.value) * 100).toFixed(1)
  }
}))

// Spending data uses short English month names ("Jan").
const translateMonth = (month) => {
  if (!month) return ''
  const key = `months.${String(month).slice(0, 3).toLowerCase()}`
  const label = t(key)
  return label === key ? month : label
}

const close = () => {
  emit('close')
}
</script>

<style scoped>
.cost-summary {
  margin-bottom: 2rem;
}

.summary-card {
  padding: 1.5rem;
  border-radius: 10px;
  text-align: center;
}

.summary-card.total {
  background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
  color: white;
}

.summary-label {
  font-size: 0.875rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  opacity: 0.9;
  margin-bottom: 0.5rem;
}

.summary-value {
  font-size: 2.25rem;
  font-weight: 700;
}

.cost-breakdown {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.cost-item {
  padding: 1.25rem;
  border-radius: 10px;
  border: 2px solid;
}

.cost-item.procurement {
  border-color: #93c5fd;
  background: #eff6ff;
}

.cost-item.operational {
  border-color: #c4b5fd;
  background: #f5f3ff;
}

.cost-item.labor {
  border-color: #86efac;
  background: #f0fdf4;
}

.cost-item.overhead {
  border-color: #fcd34d;
  background: #fffbeb;
}

.cost-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 0.5rem;
}

.cost-icon {
  width: 48px;
  height: 48px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cost-item.procurement .cost-icon {
  background: #3b82f6;
  color: white;
}

.cost-item.operational .cost-icon {
  background: #8b5cf6;
  color: white;
}

.cost-item.labor .cost-icon {
  background: #10b981;
  color: white;
}

.cost-item.overhead .cost-icon {
  background: #f59e0b;
  color: white;
}

.cost-info {
  flex: 1;
}

.cost-name {
  font-weight: 600;
  color: #0f172a;
  font-size: 1rem;
  margin-bottom: 0.25rem;
}

.cost-amount {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
}

.cost-percentage {
  font-size: 0.875rem;
  color: #64748b;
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

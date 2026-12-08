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
            <component :is="item.icon" class="icon" aria-hidden="true" />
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
      <button type="button" class="btn btn-secondary" @click="close">{{ t('common.close') }}</button>
    </template>
  </BaseModal>
</template>

<script setup>
import { computed, markRaw } from 'vue'
import { ShoppingCart, Clock, Users, Building2 } from '@lucide/vue'
import BaseModal from './BaseModal.vue'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'

const { t, currentCurrency } = useI18n()

const props = defineProps({
  isOpen: {
    type: Boolean,
    default: false,
  },
  costData: {
    type: Object,
    default: null,
  },
})

const emit = defineEmits(['close'])

// Lucide icon per cost type.
const ICONS = {
  procurement: ShoppingCart,
  operational: Clock,
  labor: Users,
  overhead: Building2,
}
const COST_KEYS = ['procurement', 'operational', 'labor', 'overhead']

const amountOf = (key) => {
  const value = Number(props.costData?.[key])
  return Number.isFinite(value) ? value : 0
}

const totalCosts = computed(() => COST_KEYS.reduce((sum, key) => sum + amountOf(key), 0))

const breakdown = computed(() =>
  COST_KEYS.map((key) => {
    const amount = amountOf(key)
    return {
      key,
      amount,
      icon: markRaw(ICONS[key]),
      percent: totalCosts.value === 0 ? '0.0' : ((amount / totalCosts.value) * 100).toFixed(1),
    }
  })
)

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
  margin-bottom: var(--space-6);
}

.summary-card {
  padding: var(--space-6);
  border-radius: var(--radius-lg);
  text-align: center;
}

.summary-card.total {
  background: var(--color-accent-subtle);
  color: var(--color-accent-text);
}

.summary-label {
  margin-bottom: var(--space-2);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.summary-value {
  font-size: var(--text-2xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
}

.cost-breakdown {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.cost-item {
  padding: var(--space-4);
  border-radius: var(--radius-lg);
  border: 1px solid var(--color-border);
  background: var(--color-surface);
}

.cost-header {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-2);
}

.cost-icon {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  width: var(--icon-tile);
  height: var(--icon-tile);
  border-radius: var(--radius-md);
}

.cost-item.procurement .cost-icon {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.cost-item.operational .cost-icon {
  background: var(--color-surface-subtle);
  color: var(--chart-4);
}

.cost-item.labor .cost-icon {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.cost-item.overhead .cost-icon {
  background: var(--color-warning-bg);
  color: var(--color-warning);
}

.cost-icon .icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.cost-info {
  flex: 1;
}

.cost-name {
  margin-bottom: var(--space-1);
  font-size: var(--text-base);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.cost-amount {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
}

.cost-percentage {
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
}
</style>

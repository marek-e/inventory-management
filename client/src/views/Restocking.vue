<template>
  <div class="restocking">
    <p class="page-subtitle">{{ t('restocking.description') }}</p>

    <div v-if="loading" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else-if="error && !data" class="error error-block" role="alert">
      <span>{{ errorText }}</span>
      <button type="button" class="btn btn-secondary" @click="init">{{ t('common.retry') }}</button>
    </div>
    <template v-else>
      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ formatCurrency(budget, currentCurrency) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.allocated') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(totalCost, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ formatCurrencyWithDecimals(remainingBudget, currentCurrency, 2) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('restocking.itemsRecommended') }}</div>
          <div class="stat-value">{{ items.length }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.budgetTitle') }}</h3>
        </div>
        <div class="budget-control">
          <label class="budget-label" for="budget-slider">{{ t('restocking.budgetLabel') }}</label>
          <input
            id="budget-slider"
            class="budget-slider"
            type="range"
            min="0"
            :max="sliderMax"
            :step="step"
            v-model.number="budget"
            :style="{ '--slider-fill': (sliderMax ? (budget / sliderMax) * 100 : 0) + '%' }"
            :disabled="submitting"
            :aria-valuetext="formatCurrency(budget, currentCurrency)"
            @input="onBudgetInput"
          />
          <span class="budget-value">{{ formatCurrency(budget, currentCurrency) }}</span>
        </div>
      </div>

      <div v-if="error" class="error" role="alert">{{ errorText }}</div>
      <div v-if="successOrder" class="success-message" role="status">
        {{ t('restocking.orderPlaced', { orderNumber: successOrder.order_number }) }}
        <router-link to="/orders">{{ t('restocking.viewInOrders') }}</router-link>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            class="btn btn-primary"
            :disabled="items.length === 0 || submitting || orderPlaced"
            @click="placeOrder"
          >
            {{ submitting ? t('restocking.placingOrder') : t('restocking.placeOrder') }}
          </button>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.item') }}</th>
                <th>{{ t('restocking.table.trend') }}</th>
                <th>{{ t('restocking.table.demandGap') }}</th>
                <th>{{ t('restocking.table.quantity') }}</th>
                <th>{{ t('restocking.table.unitCost') }}</th>
                <th>{{ t('restocking.table.lineTotal') }}</th>
                <th>{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="items.length === 0">
                <td colspan="8">{{ t('restocking.empty') }}</td>
              </tr>
              <tr v-for="item in items" :key="item.sku">
                <td class="nowrap">
                  <strong>{{ item.sku }}</strong>
                </td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.gap.toLocaleString() }}</td>
                <td>
                  {{ item.recommended_quantity.toLocaleString() }}
                  <span v-if="!item.fully_funded" class="badge warning">{{ t('restocking.partial') }}</span>
                </td>
                <td class="nowrap">{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td class="nowrap">
                  <strong>{{ formatCurrencyWithDecimals(item.line_total, currentCurrency, 2) }}</strong>
                </td>
                <td class="nowrap">{{ t('restocking.leadTimeDays', { days: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </template>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api, describeApiError } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyWithDecimals } from '../utils/currency'

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, translateProductName } = useI18n()

    const loading = ref(true)
    const error = ref(null)
    const data = ref(null)
    const budget = ref(0)
    const maxBudget = ref(0)
    const submitting = ref(false)
    const successOrder = ref(null)
    // Set after a successful order so the same recommendation can't be submitted twice;
    // cleared when the budget changes
    const orderPlaced = ref(false)
    let debounceTimer = null
    let requestId = 0
    // The in-flight recommendations request, so placeOrder can wait for it
    let pendingFetch = null

    // error holds { key, params?, prefixKey? } so the message follows a language switch
    const errorText = computed(() => {
      const e = error.value
      if (!e) return ''
      const message = t(e.key, e.params)
      return e.prefixKey ? `${t(e.prefixKey)} ${message}` : message
    })

    const items = computed(() => (data.value ? data.value.items : []))
    const totalCost = computed(() => (data.value ? data.value.total_cost : 0))
    const remainingBudget = computed(() => (data.value ? data.value.remaining_budget : 0))

    const step = computed(() => {
      const raw = maxBudget.value / 100
      if (raw <= 1) return 1
      const magnitude = Math.pow(10, Math.floor(Math.log10(raw)))
      return Math.max(1, Math.round(raw / magnitude) * magnitude)
    })

    // Round the slider's max up to a whole step so the top of the slider funds every gap
    const sliderMax = computed(() => Math.ceil(maxBudget.value / step.value) * step.value)

    // Resolves to true when data.value now holds recommendations for the current budget
    const fetchRecommendations = () => {
      const id = ++requestId
      const request = (async () => {
        try {
          const result = await api.getRestockRecommendations(budget.value)
          if (id !== requestId) return false
          data.value = result
          error.value = null
          return true
        } catch (err) {
          if (id !== requestId) return false
          console.error('Failed to load recommendations:', err)
          error.value = { prefixKey: 'restocking.loadError', ...describeApiError(err) }
          return false
        }
      })()
      pendingFetch = request
      request.finally(() => {
        if (pendingFetch === request) pendingFetch = null
      })
      return request
    }

    const onBudgetInput = () => {
      orderPlaced.value = false
      successOrder.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(() => {
        debounceTimer = null
        fetchRecommendations()
      }, 250)
    }

    const init = async () => {
      try {
        loading.value = true
        error.value = null
        const initial = await api.getRestockRecommendations(0)
        maxBudget.value = initial.max_budget
        budget.value = Math.round((initial.max_budget * 0.5) / step.value) * step.value
        data.value = initial
        if (!(await fetchRecommendations())) {
          // Keep the slider consistent with the recommendations actually shown
          budget.value = data.value.budget
        }
      } catch (err) {
        console.error('Failed to load recommendations:', err)
        error.value = { prefixKey: 'restocking.loadError', ...describeApiError(err) }
      } finally {
        loading.value = false
      }
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value || orderPlaced.value) return
      submitting.value = true
      error.value = null
      successOrder.value = null
      try {
        // Make sure the order matches the slider: flush a pending debounce and wait for any
        // in-flight refresh. If the refresh fails, fetchRecommendations has already set error.
        if (debounceTimer) {
          clearTimeout(debounceTimer)
          debounceTimer = null
          fetchRecommendations()
        }
        if (pendingFetch && !(await pendingFetch)) return
        if (!data.value || data.value.budget !== budget.value) {
          error.value = { key: 'restocking.outOfDate' }
          return
        }
        if (items.value.length === 0) return
        const order = await api.createRestockOrder({
          items: items.value.map((i) => ({ sku: i.sku, quantity: i.recommended_quantity })),
          budget: data.value.budget,
        })
        successOrder.value = order
        orderPlaced.value = true
      } catch (err) {
        console.error('Failed to place restock order:', err)
        error.value = { prefixKey: 'restocking.orderError', ...describeApiError(err) }
      } finally {
        submitting.value = false
      }
    }

    onMounted(init)
    onBeforeUnmount(() => clearTimeout(debounceTimer))

    return {
      t,
      currentCurrency,
      translateProductName,
      formatCurrency,
      formatCurrencyWithDecimals,
      loading,
      error,
      errorText,
      init,
      data,
      budget,
      maxBudget,
      step,
      sliderMax,
      items,
      totalCost,
      remainingBudget,
      submitting,
      orderPlaced,
      successOrder,
      onBudgetInput,
      placeOrder,
    }
  },
}
</script>

<style scoped>
.restocking {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
}

/* The page grid supplies the spacing */
.restocking .stats-grid,
.restocking .card,
.restocking .error {
  margin: 0;
}

.error-block {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

.page-subtitle {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.budget-control {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-3) var(--space-4);
}

.budget-label {
  font-weight: var(--weight-semibold);
  color: var(--color-text);
}

.budget-value {
  min-width: var(--slider-value-width);
  text-align: right;
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
}

/* Range slider: filled part = accent, remainder = surface-active */
.budget-slider {
  flex: 1;
  min-width: 0;
  height: var(--slider-thumb-size);
  margin: 0;
  background: transparent;
  cursor: pointer;
  -webkit-appearance: none;
  appearance: none;
}

.budget-slider:focus-visible {
  outline: none;
}

.budget-slider:disabled {
  cursor: not-allowed;
  opacity: 0.5;
}

.budget-slider::-webkit-slider-runnable-track {
  height: var(--slider-track-height);
  border-radius: var(--radius-full);
  background: linear-gradient(
    to right,
    var(--color-accent) var(--slider-fill, 0%),
    var(--color-surface-active) var(--slider-fill, 0%)
  );
}

.budget-slider::-moz-range-track {
  height: var(--slider-track-height);
  border-radius: var(--radius-full);
  background: var(--color-surface-active);
}

.budget-slider::-moz-range-progress {
  height: var(--slider-track-height);
  border-radius: var(--radius-full);
  background: var(--color-accent);
}

.budget-slider::-webkit-slider-thumb {
  -webkit-appearance: none;
  appearance: none;
  width: var(--slider-thumb-size);
  height: var(--slider-thumb-size);
  margin-top: calc((var(--slider-track-height) - var(--slider-thumb-size)) / 2);
  border: 2px solid var(--color-surface);
  border-radius: var(--radius-full);
  background: var(--color-accent);
  box-shadow: var(--shadow-sm);
  transition: background-color var(--duration-fast) var(--ease);
}

.budget-slider::-moz-range-thumb {
  width: var(--slider-thumb-size);
  height: var(--slider-thumb-size);
  box-sizing: border-box;
  border: 2px solid var(--color-surface);
  border-radius: var(--radius-full);
  background: var(--color-accent);
  box-shadow: var(--shadow-sm);
  transition: background-color var(--duration-fast) var(--ease);
}

.budget-slider:hover:not(:disabled)::-webkit-slider-thumb {
  background: var(--color-accent-hover);
}

.budget-slider:hover:not(:disabled)::-moz-range-thumb {
  background: var(--color-accent-hover);
}

.budget-slider:focus-visible::-webkit-slider-thumb {
  box-shadow: var(--focus-ring);
}

.budget-slider:focus-visible::-moz-range-thumb {
  box-shadow: var(--focus-ring);
}

.success-message {
  padding: var(--space-3) var(--space-4);
  border: 1px solid var(--color-success);
  border-radius: var(--radius-md);
  background: var(--color-success-bg);
  color: var(--color-success-text);
  font-size: var(--text-base);
}

.success-message a {
  margin-left: var(--space-2);
  font-weight: var(--weight-semibold);
  color: var(--color-success-text);
}

.success-message a:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
  border-radius: var(--radius-sm);
}

td .badge {
  margin-left: var(--space-2);
}

@media (max-width: 640px) {
  .budget-slider {
    flex-basis: 100%;
    order: 3;
  }

  .budget-value {
    margin-left: auto;
  }
}
</style>

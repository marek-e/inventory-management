<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else-if="error && !data" class="error error-block" role="alert">
      <span>{{ errorText }}</span>
      <button type="button" class="retry-button" @click="init">{{ t('common.retry') }}</button>
    </div>
    <div v-else>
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
        <div class="card-header header-row">
          <h3 class="card-title">{{ t('restocking.recommendations') }} ({{ items.length }})</h3>
          <button
            class="place-order-button"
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
                <td><strong>{{ item.sku }}</strong></td>
                <td>{{ translateProductName(item.name) }}</td>
                <td>
                  <span :class="['badge', item.trend]">{{ t(`trends.${item.trend}`) }}</span>
                </td>
                <td>{{ item.gap.toLocaleString() }}</td>
                <td>
                  {{ item.recommended_quantity.toLocaleString() }}
                  <span v-if="!item.fully_funded" class="badge warning">{{ t('restocking.partial') }}</span>
                </td>
                <td>{{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(item.line_total, currentCurrency, 2) }}</strong></td>
                <td>{{ t('restocking.leadTimeDays', { days: item.lead_time_days }) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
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
          items: items.value.map(i => ({ sku: i.sku, quantity: i.recommended_quantity })),
          budget: data.value.budget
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
      placeOrder
    }
  }
}
</script>

<style scoped>
.budget-control {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem 1rem;
  padding: 0.5rem 1.5rem 1.5rem;
}

.budget-label {
  font-weight: 600;
  color: #0f172a;
}

.budget-slider {
  flex: 1 1 160px;
  min-width: 0;
  accent-color: #3b82f6;
}

.budget-value {
  min-width: 110px;
  text-align: right;
  font-weight: 600;
  color: #0f172a;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.place-order-button {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 6px;
  background: #3b82f6;
  color: white;
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.2s ease;
}

.place-order-button:hover:not(:disabled) {
  background: #2563eb;
}

.place-order-button:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.success-message {
  margin-bottom: 1rem;
  padding: 0.75rem 1rem;
  border: 1px solid #bbf7d0;
  border-radius: 8px;
  background: #f0fdf4;
  color: #166534;
}

.success-message a {
  margin-left: 0.5rem;
  font-weight: 600;
  color: #166534;
}

td .badge {
  margin-left: 0.5rem;
}

.error-block {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.retry-button {
  padding: 0.375rem 0.875rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: white;
  color: #0f172a;
  font-size: 0.875rem;
  font-weight: 500;
  cursor: pointer;
  flex-shrink: 0;
}

.retry-button:hover {
  background: #f1f5f9;
}
</style>

<template>
  <div class="demand">
    <div class="page-header">
      <h2>{{ t('demand.title') }}</h2>
      <p>{{ t('demand.description') }}</p>
    </div>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="retry-button" @click="loadForecasts">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else class="view-content" :class="{ refreshing: loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="demand-trend-cards">
        <div v-for="card in trendCards" :key="card.trend" :class="['trend-card', `${card.trend}-card`]">
          <div class="trend-header">
            <div class="trend-icon" aria-hidden="true">{{ card.icon }}</div>
            <div>
              <div class="trend-label">{{ t(card.labelKey) }}</div>
              <div class="trend-count">{{ t('demand.itemsCount', { count: card.rows.length }) }}</div>
            </div>
          </div>
          <div class="trend-items">
            <div v-for="row in card.rows.slice(0, 5)" :key="row.forecast.id" class="trend-item">
              <span class="item-name">{{ row.name }}</span>
              <span :class="['item-change', row.changeClass]">{{ row.changeText }}</span>
            </div>
            <div v-if="card.rows.length > 5" class="more-items">
              {{ t('demand.moreCount', { count: card.rows.length - 5 }) }}
            </div>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('demand.demandForecasts') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('demand.table.sku') }}</th>
                <th>{{ t('demand.table.itemName') }}</th>
                <th>{{ t('demand.table.currentDemand') }}</th>
                <th>{{ t('demand.table.forecastedDemand') }}</th>
                <th>{{ t('demand.table.change') }}</th>
                <th>{{ t('demand.table.trend') }}</th>
                <th>{{ t('demand.table.period') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="rows.length === 0">
                <td colspan="7" class="empty-cell">{{ t('demand.empty') }}</td>
              </tr>
              <tr v-for="row in rows" :key="row.forecast.id">
                <td><strong>{{ row.forecast.item_sku }}</strong></td>
                <td>{{ row.name }}</td>
                <td>{{ row.forecast.current_demand }}</td>
                <td><strong>{{ row.forecast.forecasted_demand }}</strong></td>
                <td>
                  <span :class="['change-value', row.changeClass]">{{ row.changeText }}</span>
                </td>
                <td>
                  <span :class="['badge', row.forecast.trend]">
                    {{ t(`trends.${row.forecast.trend}`) }}
                  </span>
                </td>
                <td>{{ row.period }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, shallowRef, onMounted, onBeforeUnmount, watch, computed } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

const TRENDS = [
  { trend: 'increasing', icon: '↑', labelKey: 'demand.increasingDemand' },
  { trend: 'stable', icon: '→', labelKey: 'demand.stableDemand' },
  { trend: 'decreasing', icon: '↓', labelKey: 'demand.decreasingDemand' }
]

// "Next 30 days" / "Next 3 months" from the API
const PERIOD_PATTERN = /^next\s+(\d+)\s+(day|month)s?$/i

export default {
  name: 'Demand',
  setup() {
    const { t, translateProductName } = useI18n()

    const loaded = ref(false)
    const loading = ref(false)
    const error = ref(null)
    // Forecasts don't depend on the filters, so they are fetched once
    const allForecasts = shallowRef(null)
    // SKUs matching the location/category filters; null when no filter is active
    const validSkus = shallowRef(null)

    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    const notAvailable = computed(() => t('common.notAvailable'))

    const translatePeriod = (period) => {
      const match = PERIOD_PATTERN.exec(period || '')
      if (!match) return period || notAvailable.value
      const count = Number(match[1])
      return match[2].toLowerCase() === 'day'
        ? t('demand.periodNextDays', { count })
        : t('demand.periodNextMonths', { count })
    }

    // Everything the template shows per forecast, computed once per data/locale change
    const rows = computed(() => {
      const forecasts = allForecasts.value || []
      const skus = validSkus.value
      return forecasts
        .filter(f => !skus || skus.has(f.item_sku))
        .map(forecast => {
          const delta = forecast.forecasted_demand - forecast.current_demand
          const pct = forecast.current_demand ? (delta / forecast.current_demand) * 100 : null
          let changeText = notAvailable.value
          let changeClass = 'change-flat'
          if (pct !== null) {
            const fixed = pct.toFixed(1)
            changeText = `${pct > 0 ? '+' : ''}${fixed}%`
            // Within +/-2% counts as stable
            if (Math.abs(pct) > 2) changeClass = delta > 0 ? 'change-up' : 'change-down'
          }
          return {
            forecast,
            name: translateProductName(forecast.item_name),
            changeText,
            changeClass,
            period: translatePeriod(forecast.period)
          }
        })
    })

    const trendCards = computed(() => {
      const groups = { increasing: [], stable: [], decreasing: [] }
      for (const row of rows.value) groups[row.forecast.trend]?.push(row)
      return TRENDS.map(card => ({ ...card, rows: groups[card.trend] }))
    })

    let controller = null

    const loadForecasts = async () => {
      controller?.abort()
      const current = new AbortController()
      controller = current
      const { signal } = current

      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const filtered = filters.warehouse !== 'all' || filters.category !== 'all'
        const [forecastsData, inventoryData] = await Promise.all([
          allForecasts.value ? null : api.getDemandForecasts({ signal }),
          filtered
            ? api.getInventory({ warehouse: filters.warehouse, category: filters.category }, { signal })
            : null
        ])
        if (signal.aborted) return
        if (forecastsData) allForecasts.value = forecastsData
        validSkus.value = inventoryData ? new Set(inventoryData.map(item => item.sku)) : null
        loaded.value = true
      } catch (err) {
        if (isAbortError(err) || signal.aborted) return
        console.error('Failed to load demand forecasts:', err)
        error.value = describeApiError(err)
      } finally {
        if (controller === current) {
          loading.value = false
          controller = null
        }
      }
    }

    watch([selectedLocation, selectedCategory], () => {
      loadForecasts()
    })

    onMounted(loadForecasts)
    onBeforeUnmount(() => controller?.abort())

    return {
      t,
      loaded,
      loading,
      error,
      rows,
      trendCards,
      loadForecasts
    }
  }
}
</script>

<style scoped>
.demand {
  position: relative;
}

.view-content {
  transition: opacity 0.15s ease;
}

.view-content.refreshing {
  opacity: 0.6;
}

.refresh-indicator {
  position: absolute;
  top: 0.5rem;
  right: 0;
  font-size: 0.813rem;
  color: #64748b;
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

.empty-cell {
  text-align: center;
  color: #64748b;
  padding: 2rem;
}

.demand-trend-cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(320px, 100%), 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.trend-card {
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 1.5rem;
  transition: all 0.2s ease;
}

.trend-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
}

.increasing-card {
  border-left: 4px solid #10b981;
}

.stable-card {
  border-left: 4px solid #3b82f6;
}

.decreasing-card {
  border-left: 4px solid #ef4444;
}

.trend-header {
  display: flex;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
  padding-bottom: 1rem;
  border-bottom: 1px solid #f1f5f9;
}

.trend-icon {
  width: 48px;
  height: 48px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  font-size: 1.75rem;
  font-weight: 700;
  flex-shrink: 0;
}

.increasing-card .trend-icon {
  background: #d1fae5;
  color: #047857;
}

.stable-card .trend-icon {
  background: #dbeafe;
  color: #1d4ed8;
}

.decreasing-card .trend-icon {
  background: #fee2e2;
  color: #b91c1c;
}

.trend-label {
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.trend-count {
  font-size: 1.5rem;
  font-weight: 700;
  color: #0f172a;
  margin-top: 0.25rem;
}

.trend-items {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.trend-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0.5rem 0.75rem;
  background: #f8fafc;
  border-radius: 6px;
  transition: background 0.2s;
}

.trend-item:hover {
  background: #f1f5f9;
}

.item-name {
  font-size: 0.875rem;
  color: #0f172a;
  font-weight: 500;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: 1rem;
}

.item-change {
  font-size: 0.813rem;
  font-weight: 700;
  flex-shrink: 0;
}

.change-value {
  font-weight: 600;
}

/* Text colors meet 4.5:1 on white and on #f8fafc; the sign carries the meaning too */
.change-up {
  color: #047857;
}

.change-down {
  color: #b91c1c;
}

.change-flat {
  color: #1d4ed8;
}

.more-items {
  font-size: 0.813rem;
  color: #64748b;
  font-style: italic;
  text-align: center;
  padding: 0.5rem;
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .trend-card,
  .trend-item {
    transition: none;
  }
}
</style>

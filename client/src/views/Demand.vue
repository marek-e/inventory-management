<template>
  <div class="demand">
    <p class="page-subtitle">{{ t('demand.description') }}</p>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="btn btn-secondary" @click="loadForecasts">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else class="view-content" :class="{ refreshing: loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="demand-trend-cards">
        <div v-for="card in trendCards" :key="card.trend" class="card trend-card">
          <div class="trend-header">
            <div :class="['trend-icon', card.trend]"><component :is="card.icon" class="icon" aria-hidden="true" /></div>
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
                <td class="nowrap">
                  <strong>{{ row.forecast.item_sku }}</strong>
                </td>
                <td>{{ row.name }}</td>
                <td>{{ row.forecast.current_demand }}</td>
                <td>
                  <strong>{{ row.forecast.forecasted_demand }}</strong>
                </td>
                <td>
                  <span :class="['change-value', row.changeClass]">{{ row.changeText }}</span>
                </td>
                <td>
                  <span :class="['badge', row.forecast.trend]">
                    {{ t(`trends.${row.forecast.trend}`) }}
                  </span>
                </td>
                <td class="nowrap">{{ row.period }}</td>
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
import { TrendingUp, ArrowRight, TrendingDown } from '@lucide/vue'

const TRENDS = [
  { trend: 'increasing', icon: 'TrendingUp', labelKey: 'demand.increasingDemand' },
  { trend: 'stable', icon: 'ArrowRight', labelKey: 'demand.stableDemand' },
  { trend: 'decreasing', icon: 'TrendingDown', labelKey: 'demand.decreasingDemand' },
]

// "Next 30 days" / "Next 3 months" from the API
const PERIOD_PATTERN = /^next\s+(\d+)\s+(day|month)s?$/i

export default {
  name: 'Demand',
  components: { TrendingUp, ArrowRight, TrendingDown },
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
        .filter((f) => !skus || skus.has(f.item_sku))
        .map((forecast) => {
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
            period: translatePeriod(forecast.period),
          }
        })
    })

    const trendCards = computed(() => {
      const groups = { increasing: [], stable: [], decreasing: [] }
      for (const row of rows.value) groups[row.forecast.trend]?.push(row)
      return TRENDS.map((card) => ({ ...card, rows: groups[card.trend] }))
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
          filtered ? api.getInventory({ warehouse: filters.warehouse, category: filters.category }, { signal }) : null,
        ])
        if (signal.aborted) return
        if (forecastsData) allForecasts.value = forecastsData
        validSkus.value = inventoryData ? new Set(inventoryData.map((item) => item.sku)) : null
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
      loadForecasts,
    }
  },
}
</script>

<style scoped>
.demand,
.view-content {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
}

.page-subtitle {
  font-size: var(--text-base);
  color: var(--color-text-muted);
}

.demand {
  position: relative;
}

.view-content {
  transition: opacity var(--duration) var(--ease);
}

.view-content.refreshing {
  opacity: 0.6;
}

.refresh-indicator {
  position: absolute;
  top: 0;
  right: 0;
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.error-block {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

.empty-cell {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-8);
}

.demand-trend-cards {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: var(--space-6);
}

.demand .card {
  margin-bottom: 0;
}

.trend-card {
  transition: box-shadow var(--duration) var(--ease);
}

.trend-card:hover {
  box-shadow: var(--shadow-md);
}

.trend-header {
  display: flex;
  align-items: center;
  gap: var(--space-4);
  margin-bottom: var(--space-4);
  padding-bottom: var(--space-4);
  border-bottom: 1px solid var(--color-border);
}

.trend-icon {
  width: var(--icon-tile);
  height: var(--icon-tile);
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--radius-lg);
  flex-shrink: 0;
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.trend-icon.increasing {
  background: var(--color-success-bg);
  color: var(--color-success);
}

.trend-icon.stable {
  background: var(--color-info-bg);
  color: var(--color-info);
}

.trend-icon.decreasing {
  background: var(--color-danger-bg);
  color: var(--color-danger);
}

.trend-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.trend-count {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  letter-spacing: var(--tracking-tight);
  color: var(--color-text);
  margin-top: var(--space-1);
}

.trend-items {
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

.trend-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: var(--space-2) var(--space-3);
  background: var(--color-surface-subtle);
  border-radius: var(--radius-sm);
  transition: background var(--duration) var(--ease);
}

.trend-item:hover {
  background: var(--color-surface-active);
}

.item-name {
  font-size: var(--text-base);
  color: var(--color-text);
  font-weight: var(--weight-medium);
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  margin-right: var(--space-4);
}

.item-change {
  font-size: var(--text-sm);
  font-weight: var(--weight-bold);
  flex-shrink: 0;
  font-variant-numeric: tabular-nums;
}

.change-value {
  font-weight: var(--weight-semibold);
  font-variant-numeric: tabular-nums;
}

/* The sign carries the meaning too */
.change-up {
  color: var(--color-success-text);
}

.change-down {
  color: var(--color-danger-text);
}

.change-flat {
  color: var(--color-info-text);
}

.more-items {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  font-style: italic;
  text-align: center;
  padding: var(--space-2);
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .trend-card,
  .trend-item {
    transition: none;
  }
}

@media (max-width: 1024px) {
  .demand-trend-cards {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

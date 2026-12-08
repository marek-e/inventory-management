<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ t('reports.loadError') }}{{ error.message }}</div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.quarterly.quarter') }}</th>
                <th>{{ t('reports.quarterly.totalOrders') }}</th>
                <th>{{ t('reports.quarterly.totalRevenue') }}</th>
                <th>{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th>{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="quarterlyData.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="q in quarterlyData" :key="q.quarter">
                <td><strong>{{ formatQuarter(q.quarter) }}</strong></td>
                <td>{{ toNumber(q.total_orders) }}</td>
                <td>{{ formatMoney(q.total_revenue) }}</td>
                <td>{{ formatMoney(q.avg_order_value) }}</td>
                <td>
                  <span :class="getFulfillmentClass(q.fulfillment_rate)">
                    {{ formatRate(q.fulfillment_rate) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Monthly Trends Chart -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.monthlyTrend.title') }}</h3>
        </div>
        <div v-if="monthlyRows.length === 0" class="empty-state">{{ t('common.noData') }}</div>
        <div v-else class="chart-container">
          <div class="bar-chart" role="img" :aria-label="t('reports.monthlyTrend.chartLabel')">
            <div v-for="row in monthlyRows" :key="row.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :class="{ 'empty-bar': row.revenue <= 0 }"
                  :style="{ height: getBarHeight(row.revenue) + 'px' }"
                  :title="`${formatMonth(row.month)}: ${formatMoney(row.revenue)}`"
                ></div>
              </div>
              <div class="bar-label">{{ formatMonth(row.month) }}</div>
            </div>
          </div>
        </div>
      </div>

      <!-- Month-over-Month Comparison -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.monthOverMonth.title') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('reports.monthOverMonth.month') }}</th>
                <th>{{ t('reports.monthOverMonth.orders') }}</th>
                <th>{{ t('reports.monthOverMonth.revenue') }}</th>
                <th>{{ t('reports.monthOverMonth.change') }}</th>
                <th>{{ t('reports.monthOverMonth.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="monthlyRows.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="row in monthlyRows" :key="row.month">
                <td><strong>{{ formatMonth(row.month) }}</strong></td>
                <td>{{ row.orderCount }}</td>
                <td>{{ formatMoney(row.revenue) }}</td>
                <td>
                  <span v-if="row.hasPrevious" :class="getChangeClass(row.change)">
                    {{ formatChange(row.change) }}
                  </span>
                  <span v-else>-</span>
                </td>
                <td>
                  <span v-if="row.hasPrevious" :class="getChangeClass(row.change)">
                    {{ formatGrowthRate(row.growthRate) }}
                  </span>
                  <span v-else>-</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.totalRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ formatMoney(avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.totalOrders') }}</div>
          <div class="stat-value">{{ totalOrders }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.bestQuarter') }}</div>
          <div class="stat-value">{{ bestQuarter }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, watch, onMounted } from 'vue'
import { api } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'

const BAR_MAX_HEIGHT = 200
const MONTH_KEYS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']

export default {
  name: 'Reports',
  setup() {
    const { t, currentCurrency } = useI18n()
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loading = ref(true)
    const error = ref(null)
    const quarterlyData = ref([])
    const monthlyData = ref([])

    // Guards against out-of-order responses when filters change quickly
    let latestRequestId = 0

    const loadData = async () => {
      const requestId = ++latestRequestId
      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters),
          api.getMonthlyTrends(filters)
        ])
        if (requestId !== latestRequestId) return
        quarterlyData.value = Array.isArray(quarterly) ? quarterly : []
        monthlyData.value = Array.isArray(monthly) ? monthly : []
      } catch (err) {
        if (requestId !== latestRequestId) return
        // Keep only the raw message; the translated prefix is rendered in the template
        error.value = { message: err?.message || '' }
      } finally {
        if (requestId === latestRequestId) loading.value = false
      }
    }

    const toNumber = (value) => {
      const num = Number(value)
      return Number.isFinite(num) ? num : 0
    }

    const formatMoney = (amount) => formatCurrencyWithDecimals(toNumber(amount), currentCurrency.value, 2)

    // "YYYY-MM" -> localized short month + year; invalid input is returned as-is
    const formatMonth = (monthStr) => {
      const match = /^(\d{4})-(\d{2})$/.exec(monthStr || '')
      if (!match) return monthStr || '-'
      const monthIndex = Number(match[2]) - 1
      if (monthIndex < 0 || monthIndex > 11) return monthStr
      return t('reports.monthLabel', { month: t(`months.${MONTH_KEYS[monthIndex]}`), year: match[1] })
    }

    // "Q1-2025" -> localized quarter label; unknown formats are returned as-is
    const formatQuarter = (quarterStr) => {
      const match = /^Q([1-4])-(\d{4})$/.exec(quarterStr || '')
      if (!match) return quarterStr || '-'
      return t('reports.quarterLabel', { quarter: match[1], year: match[2] })
    }

    const formatRate = (rate) => {
      const num = Number(rate)
      return Number.isFinite(num) ? `${num.toFixed(1)}%` : '-'
    }

    const getFulfillmentClass = (rate) => {
      const num = toNumber(rate)
      if (num >= 90) return 'badge success'
      if (num >= 75) return 'badge warning'
      return 'badge danger'
    }

    const sortedMonthly = computed(() => {
      return monthlyData.value
        .filter(m => m && typeof m.month === 'string')
        .sort((a, b) => a.month.localeCompare(b.month))
    })

    const monthlyRows = computed(() => {
      return sortedMonthly.value.map((m, i) => {
        const revenue = toNumber(m.revenue)
        const prev = i > 0 ? sortedMonthly.value[i - 1] : null
        const prevRevenue = prev ? toNumber(prev.revenue) : null
        const change = prev ? revenue - prevRevenue : null
        const growthRate = prev && prevRevenue !== 0 ? (change / prevRevenue) * 100 : null
        return {
          month: m.month,
          orderCount: toNumber(m.order_count),
          revenue,
          hasPrevious: prev !== null,
          change,
          growthRate
        }
      })
    })

    const maxRevenue = computed(() => {
      return monthlyRows.value.reduce((max, row) => Math.max(max, row.revenue), 0)
    })

    const getBarHeight = (revenue) => {
      if (maxRevenue.value <= 0) return 0
      return (Math.max(0, revenue) / maxRevenue.value) * BAR_MAX_HEIGHT
    }

    const getChangeClass = (change) => {
      if (change > 0) return 'positive-change'
      if (change < 0) return 'negative-change'
      return ''
    }

    const formatChange = (change) => {
      if (change > 0) return '+' + formatMoney(change)
      if (change < 0) return '-' + formatMoney(Math.abs(change))
      return formatMoney(0)
    }

    const formatGrowthRate = (rate) => {
      if (rate === null) return t('reports.notAvailable')
      const rounded = Math.round(rate * 10) / 10
      const sign = rounded > 0 ? '+' : ''
      return `${sign}${rounded.toFixed(1)}%`
    }

    const totalRevenue = computed(() => monthlyRows.value.reduce((sum, row) => sum + row.revenue, 0))

    const avgMonthlyRevenue = computed(() => {
      return monthlyRows.value.length > 0 ? totalRevenue.value / monthlyRows.value.length : 0
    })

    const totalOrders = computed(() => monthlyRows.value.reduce((sum, row) => sum + row.orderCount, 0))

    const bestQuarter = computed(() => {
      let best = null
      for (const q of quarterlyData.value) {
        if (toNumber(q.total_revenue) > 0 && (!best || toNumber(q.total_revenue) > toNumber(best.total_revenue))) {
          best = q
        }
      }
      return best ? formatQuarter(best.quarter) : '-'
    })

    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadData()
    })

    onMounted(loadData)

    return {
      t,
      loading,
      error,
      quarterlyData,
      monthlyRows,
      totalRevenue,
      avgMonthlyRevenue,
      totalOrders,
      bestQuarter,
      toNumber,
      formatMoney,
      formatMonth,
      formatQuarter,
      formatRate,
      formatChange,
      formatGrowthRate,
      getFulfillmentClass,
      getChangeClass,
      getBarHeight
    }
  }
}
</script>

<style scoped>
/* Cards, tables, stat cards, badges, loading and error use the global styles in App.vue */

.empty-cell,
.empty-state {
  text-align: center;
  color: #64748b;
}

.empty-state {
  padding: 2rem 1rem;
  font-size: 0.875rem;
}

.chart-container {
  padding: 1rem 1rem 0;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 0.5rem;
  padding-bottom: 3.5rem;
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  min-width: 0;
  max-width: 80px;
}

.bar-container {
  height: 200px;
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: #3b82f6;
  border-radius: 4px 4px 0 0;
  transition: height 0.3s ease, background-color 0.15s ease;
}

.bar:hover {
  background: #2563eb;
}

/* Zero-revenue months stay visible as a thin neutral bar */
.bar.empty-bar {
  min-height: 4px;
  background: #e2e8f0;
}

.bar-label {
  margin-top: 1.5rem;
  font-size: 0.75rem;
  color: #64748b;
  text-align: center;
  white-space: nowrap;
  transform: rotate(-45deg);
}

.positive-change {
  color: #059669;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}
</style>

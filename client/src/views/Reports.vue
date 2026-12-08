<template>
  <div class="reports">
    <div class="page-header">
      <h2>{{ t('reports.title') }}</h2>
      <p>{{ t('reports.description') }}</p>
    </div>

    <div v-if="loading" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error error-with-action" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="retry-button" @click="loadData">{{ t('common.retry') }}</button>
    </div>
    <div v-else>
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div class="table-container">
          <table class="reports-table">
            <thead>
              <tr>
                <th scope="col">{{ t('reports.quarterly.quarter') }}</th>
                <th scope="col">{{ t('reports.quarterly.totalOrders') }}</th>
                <th scope="col">{{ t('reports.quarterly.totalRevenue') }}</th>
                <th scope="col">{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th scope="col">{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="quarterlyRows.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="q in quarterlyRows" :key="q.quarter">
                <th scope="row">{{ q.label }}</th>
                <td>{{ q.ordersText }}</td>
                <td>{{ q.revenueText }}</td>
                <td>{{ q.avgText }}</td>
                <td>
                  <span :class="q.fulfillmentClass">{{ q.fulfillmentText }}</span>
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
          <div class="bar-chart" role="img" :aria-label="trendChartLabel">
            <div v-for="month in monthlyRows" :key="month.month" class="bar-wrapper">
              <div class="bar-container">
                <div
                  class="bar"
                  :class="{ 'empty-bar': month.revenue <= 0 }"
                  :style="{ height: month.barHeight + 'px' }"
                  :title="month.barTitle"
                ></div>
              </div>
              <div class="bar-label">{{ month.label }}</div>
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
          <table class="reports-table">
            <thead>
              <tr>
                <th scope="col">{{ t('reports.monthOverMonth.month') }}</th>
                <th scope="col">{{ t('reports.monthOverMonth.orders') }}</th>
                <th scope="col">{{ t('reports.monthOverMonth.revenue') }}</th>
                <th scope="col">{{ t('reports.monthOverMonth.change') }}</th>
                <th scope="col">{{ t('reports.monthOverMonth.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="monthlyRows.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="month in monthlyRows" :key="month.month">
                <th scope="row">{{ month.label }}</th>
                <td>{{ month.ordersText }}</td>
                <td>{{ month.revenueText }}</td>
                <td><span :class="month.changeClass">{{ month.changeText }}</span></td>
                <td><span :class="month.changeClass">{{ month.growthText }}</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Summary Stats -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.totalRevenue') }}</div>
          <div class="stat-value">{{ money(summaryStats.totalRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.avgMonthlyRevenue') }}</div>
          <div class="stat-value">{{ money(summaryStats.avgMonthlyRevenue) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.totalOrders') }}</div>
          <div class="stat-value">{{ formatInteger(summaryStats.totalOrders) }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('reports.summary.bestQuarter') }}</div>
          <div class="stat-value">{{ summaryStats.bestQuarter || t('common.notAvailable') }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, shallowRef, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency } from '../utils/currency'
import { formatDate } from '../utils/date'

const BAR_MAX_PX = 200
const MONTH_YEAR = { year: 'numeric', month: 'short' }
const NUMBER_LOCALES = { en: 'en-US', ja: 'ja-JP' }
const QUARTER_PATTERN = /^Q(\d)-(\d{4})$/

export default {
  name: 'Reports',
  setup() {
    const { t, currentLocale, currentCurrency } = useI18n()
    // Reports honours all four global filters; the server filters /api/reports/*.
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const loading = ref(true)
    const error = ref(null)
    const quarterlyData = shallowRef([])
    const monthlyData = shallowRef([])

    const money = (usd) => formatCurrency(usd, currentCurrency.value)

    const integerFormatter = computed(() => new Intl.NumberFormat(NUMBER_LOCALES[currentLocale.value] || 'en-US'))
    const formatInteger = (value) => integerFormatter.value.format(Number(value) || 0)

    // "Q1-2025" from the API becomes "Q1 2025" / "2025年 第1四半期".
    const quarterLabel = (quarter) => {
      const match = QUARTER_PATTERN.exec(quarter || '')
      return match ? t('reports.quarterLabel', { quarter: match[1], year: match[2] }) : quarter
    }

    // "2025-03" -> "Mar 2025" / "2025年3月"
    const monthLabel = (month) => formatDate(`${month}-01`, currentLocale.value, MONTH_YEAR, month)

    const toNumber = (value) => {
      const num = Number(value)
      return Number.isFinite(num) ? num : 0
    }

    const fulfillmentClass = (rate) => {
      const num = toNumber(rate)
      if (num >= 90) return 'badge success'
      if (num >= 75) return 'badge warning'
      return 'badge danger'
    }

    const formatRate = (rate) => {
      const num = Number(rate)
      return rate != null && Number.isFinite(num) ? `${num.toFixed(1)}%` : t('common.notAvailable')
    }

    const quarterlyRows = computed(() => quarterlyData.value.map(q => ({
      quarter: q.quarter,
      label: quarterLabel(q.quarter),
      ordersText: formatInteger(q.total_orders),
      revenueText: money(q.total_revenue),
      avgText: money(q.avg_order_value),
      fulfillmentText: formatRate(q.fulfillment_rate),
      fulfillmentClass: fulfillmentClass(q.fulfillment_rate)
    })))

    // Chronological order regardless of API order; rows without a month are dropped.
    const sortedMonthly = computed(() => monthlyData.value
      .filter(m => m && typeof m.month === 'string')
      .slice()
      .sort((a, b) => a.month.localeCompare(b.month)))

    const maxRevenue = computed(() => Math.max(0, ...sortedMonthly.value.map(m => toNumber(m.revenue))))

    const monthlyRows = computed(() => sortedMonthly.value.map((m, index) => {
      const revenue = toNumber(m.revenue)
      const previous = index > 0 ? toNumber(sortedMonthly.value[index - 1].revenue) : null
      const label = monthLabel(m.month)
      const revenueText = money(revenue)

      let changeText = t('common.notAvailable')
      let growthText = t('common.notAvailable')
      let changeClass = ''
      if (previous !== null) {
        const change = revenue - previous
        changeText = change > 0 ? `+${money(change)}` : money(change)
        changeClass = change > 0 ? 'positive-change' : change < 0 ? 'negative-change' : ''
        if (previous !== 0) {
          const rate = (change / previous) * 100
          growthText = `${rate > 0 ? '+' : ''}${rate.toFixed(1)}%`
        }
      }

      return {
        month: m.month,
        label,
        revenue,
        ordersText: formatInteger(m.order_count),
        revenueText,
        barHeight: maxRevenue.value > 0 ? (Math.max(0, revenue) / maxRevenue.value) * BAR_MAX_PX : 0,
        barTitle: `${label}: ${revenueText}`,
        changeText,
        growthText,
        changeClass
      }
    }))

    const trendChartLabel = computed(() => t('reports.monthlyTrend.chartLabel', {
      summary: monthlyRows.value.map(m => m.barTitle).join('; ')
    }))

    const summaryStats = computed(() => {
      let totalRevenue = 0
      let totalOrders = 0
      for (const m of sortedMonthly.value) {
        totalRevenue += toNumber(m.revenue)
        totalOrders += toNumber(m.order_count)
      }
      // Quarters with no revenue (e.g. filtered out entirely) never count as "best".
      let best = null
      for (const q of quarterlyData.value) {
        const revenue = toNumber(q.total_revenue)
        if (revenue > 0 && (!best || revenue > toNumber(best.total_revenue))) best = q
      }
      const monthCount = sortedMonthly.value.length
      return {
        totalRevenue,
        avgMonthlyRevenue: monthCount > 0 ? totalRevenue / monthCount : 0,
        totalOrders,
        bestQuarter: best ? quarterLabel(best.quarter) : ''
      }
    })

    let controller = null

    const loadData = async () => {
      controller?.abort()
      controller = new AbortController()
      const { signal } = controller
      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const [quarterly, monthly] = await Promise.all([
          api.getQuarterlyReports(filters, { signal }),
          api.getMonthlyTrends(filters, { signal })
        ])
        quarterlyData.value = Array.isArray(quarterly) ? quarterly : []
        monthlyData.value = Array.isArray(monthly) ? monthly : []
      } catch (err) {
        if (isAbortError(err)) return
        console.error('Error loading reports:', err)
        error.value = describeApiError(err)
      } finally {
        if (!signal.aborted) loading.value = false
      }
    }

    // A newer load aborts the in-flight one, so responses never arrive out of order.
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => loadData())

    onMounted(loadData)
    onBeforeUnmount(() => controller?.abort())

    return {
      t,
      loading,
      error,
      loadData,
      money,
      formatInteger,
      quarterlyRows,
      monthlyRows,
      trendChartLabel,
      summaryStats
    }
  }
}
</script>

<style scoped>
.reports {
  padding: 0;
}

.card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  margin-bottom: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.card-header {
  margin-bottom: 1.5rem;
}

.card-title {
  font-size: 1.25rem;
  font-weight: 600;
  color: #0f172a;
  margin: 0;
}

.reports-table {
  width: 100%;
  border-collapse: collapse;
}

.table-container {
  overflow-x: auto;
}

.reports-table thead th {
  white-space: nowrap;
  background: #f8fafc;
  padding: 0.75rem;
  text-align: left;
  font-weight: 600;
  color: #64748b;
  border-bottom: 2px solid #e2e8f0;
}

.reports-table tbody th {
  text-align: left;
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
}

.reports-table td,
.reports-table tbody th {
  padding: 0.75rem;
  border-bottom: 1px solid #e2e8f0;
}

.reports-table tr:hover {
  background: #f8fafc;
}

.chart-container {
  padding: 2rem 1rem;
  min-height: 300px;
  overflow-x: auto;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  height: 250px;
  gap: 0.5rem;
  min-width: 560px;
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
  background: linear-gradient(to top, #3b82f6, #60a5fa);
  border-radius: 4px 4px 0 0;
  transition: height 0.3s;
}

.bar:hover {
  background: linear-gradient(to top, #2563eb, #3b82f6);
}

/* Zero-revenue months stay visible as a thin neutral bar */
.bar.empty-bar,
.bar.empty-bar:hover {
  min-height: 4px;
  background: #e2e8f0;
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  color: #64748b;
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: 1.5rem;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(250px, 100%), 1fr));
  gap: 1rem;
  margin-top: 1.5rem;
}

.stat-card {
  background: white;
  border-radius: 12px;
  padding: 1.5rem;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-left: 4px solid #3b82f6;
}

.stat-label {
  font-size: 0.875rem;
  color: #64748b;
  margin-bottom: 0.5rem;
}

.stat-value {
  font-size: 1.875rem;
  font-weight: 700;
  color: #0f172a;
}

.badge {
  padding: 0.25rem 0.75rem;
  border-radius: 9999px;
  font-size: 0.875rem;
  font-weight: 500;
}

.badge.success {
  background: #dcfce7;
  color: #166534;
}

.badge.warning {
  background: #fef3c7;
  color: #92400e;
}

.badge.danger {
  background: #fee2e2;
  color: #991b1b;
}

.positive-change {
  color: #16a34a;
  font-weight: 600;
}

.negative-change {
  color: #dc2626;
  font-weight: 600;
}

.loading {
  text-align: center;
  padding: 3rem;
  color: #64748b;
}

.error {
  background: #fee2e2;
  color: #991b1b;
  padding: 1rem;
  border-radius: 8px;
  margin: 1rem 0;
}

.empty-cell,
.empty-state {
  text-align: center;
  color: #64748b;
}

.empty-state {
  padding: 2rem 1rem;
  font-size: 0.875rem;
}

.error-with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
}

.retry-button {
  flex-shrink: 0;
  padding: 0.5rem 1rem;
  background: #ffffff;
  border: 1px solid #fecaca;
  border-radius: 6px;
  color: #991b1b;
  font-weight: 600;
  font-size: 0.875rem;
  cursor: pointer;
}

.retry-button:hover {
  background: #fee2e2;
}

.retry-button:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}
</style>

<template>
  <div class="reports">
    <p class="page-subtitle">{{ t('reports.description') }}</p>

    <div v-if="loading" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error error-with-action" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="btn btn-secondary" @click="loadData">{{ t('common.retry') }}</button>
    </div>
    <div v-else class="reports-content">
      <!-- Quarterly Performance -->
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('reports.quarterly.title') }}</h3>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th scope="col">{{ t('reports.quarterly.quarter') }}</th>
                <th scope="col" class="num">{{ t('reports.quarterly.totalOrders') }}</th>
                <th scope="col" class="num">{{ t('reports.quarterly.totalRevenue') }}</th>
                <th scope="col" class="num">{{ t('reports.quarterly.avgOrderValue') }}</th>
                <th scope="col" class="num">{{ t('reports.quarterly.fulfillmentRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="quarterlyRows.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="q in quarterlyRows" :key="q.quarter">
                <th scope="row">{{ q.label }}</th>
                <td class="num">{{ q.ordersText }}</td>
                <td class="num">{{ q.revenueText }}</td>
                <td class="num">{{ q.avgText }}</td>
                <td class="num">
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
          <table>
            <thead>
              <tr>
                <th scope="col">{{ t('reports.monthOverMonth.month') }}</th>
                <th scope="col" class="num">{{ t('reports.monthOverMonth.orders') }}</th>
                <th scope="col" class="num">{{ t('reports.monthOverMonth.revenue') }}</th>
                <th scope="col" class="num">{{ t('reports.monthOverMonth.change') }}</th>
                <th scope="col" class="num">{{ t('reports.monthOverMonth.growthRate') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="monthlyRows.length === 0">
                <td colspan="5" class="empty-cell">{{ t('common.noData') }}</td>
              </tr>
              <tr v-for="month in monthlyRows" :key="month.month">
                <th scope="row">{{ month.label }}</th>
                <td class="num">{{ month.ordersText }}</td>
                <td class="num">{{ month.revenueText }}</td>
                <td class="num">
                  <span :class="month.changeClass">{{ month.changeText }}</span>
                </td>
                <td class="num">
                  <span :class="month.changeClass">{{ month.growthText }}</span>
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
    const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } = useFilters()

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

    const quarterlyRows = computed(() =>
      quarterlyData.value.map((q) => ({
        quarter: q.quarter,
        label: quarterLabel(q.quarter),
        ordersText: formatInteger(q.total_orders),
        revenueText: money(q.total_revenue),
        avgText: money(q.avg_order_value),
        fulfillmentText: formatRate(q.fulfillment_rate),
        fulfillmentClass: fulfillmentClass(q.fulfillment_rate),
      }))
    )

    // Chronological order regardless of API order; rows without a month are dropped.
    const sortedMonthly = computed(() =>
      monthlyData.value
        .filter((m) => m && typeof m.month === 'string')
        .slice()
        .sort((a, b) => a.month.localeCompare(b.month))
    )

    const maxRevenue = computed(() => Math.max(0, ...sortedMonthly.value.map((m) => toNumber(m.revenue))))

    const monthlyRows = computed(() =>
      sortedMonthly.value.map((m, index) => {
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
          changeClass,
        }
      })
    )

    const trendChartLabel = computed(() =>
      t('reports.monthlyTrend.chartLabel', {
        summary: monthlyRows.value.map((m) => m.barTitle).join('; '),
      })
    )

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
        bestQuarter: best ? quarterLabel(best.quarter) : '',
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
          api.getMonthlyTrends(filters, { signal }),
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
      summaryStats,
    }
  },
}
</script>

<style scoped>
.reports,
.reports-content {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
}

.page-subtitle {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

/* Shared .card / .stats-grid carry a bottom margin; the grid gap handles spacing here */
.reports .card,
.reports .stats-grid {
  margin-bottom: 0;
}

.error-with-action {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-4);
}

.error-with-action .btn {
  flex-shrink: 0;
}

.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* Row headers are the first cell, so they read as data rather than uppercase column heads */
tbody th[scope='row'] {
  padding: var(--space-3) var(--space-4);
  border-top: 1px solid var(--color-border);
  color: var(--color-text);
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  text-transform: none;
  letter-spacing: normal;
  white-space: nowrap;
}

.empty-cell,
.empty-state {
  text-align: center;
  color: var(--color-text-muted);
}

.empty-state {
  padding: var(--space-8) var(--space-4);
  font-size: var(--text-base);
}

.chart-container {
  padding: var(--space-4) var(--space-4) 0;
  overflow-x: auto;
}

.bar-chart {
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: var(--space-2);
  min-width: var(--chart-min-width);
}

.bar-wrapper {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  min-width: 0;
  max-width: var(--chart-column-max-width);
}

.bar-container {
  height: var(--chart-height-trend);
  display: flex;
  align-items: flex-end;
  width: 100%;
}

.bar {
  width: 100%;
  background: var(--chart-1);
  border-radius: var(--radius-sm) var(--radius-sm) 0 0;
  transition:
    height var(--duration) var(--ease),
    background-color var(--duration-fast) var(--ease);
}

.bar:hover {
  background: var(--color-accent-hover);
}

/* Zero-revenue months stay visible as a thin neutral bar */
.bar.empty-bar,
.bar.empty-bar:hover {
  min-height: var(--space-1);
  background: var(--color-border-strong);
}

.bar-label {
  font-size: var(--text-xs);
  color: var(--chart-axis);
  text-align: center;
  transform: rotate(-45deg);
  white-space: nowrap;
  margin-top: var(--space-6);
  margin-bottom: var(--space-8);
}

.positive-change {
  color: var(--color-success-text);
  font-weight: var(--weight-semibold);
}

.negative-change {
  color: var(--color-danger-text);
  font-weight: var(--weight-semibold);
}

@media (max-width: 1024px) {
  .chart-container {
    padding-inline: 0;
  }
}

@media (max-width: 640px) {
  .stats-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

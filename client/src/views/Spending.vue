<template>
  <div class="spending">
    <div class="page-header">
      <h2>{{ t('finance.title') }}</h2>
      <p>{{ t('finance.description') }}</p>
    </div>

    <div v-if="loading" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error error-with-action" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="retry-button" @click="loadData">{{ t('common.retry') }}</button>
    </div>
    <div v-else>
      <!-- Revenue & Financial KPIs -->
      <div class="stats-grid-finance">
        <div class="stat-card revenue-card">
          <div class="stat-label">{{ t('finance.totalRevenue') }}</div>
          <div class="stat-value">{{ money(revenueMetrics.totalRevenue) }}</div>
          <div class="stat-meta">
            {{ t('finance.fromOrders', { count: revenueMetrics.orderCount }) }}
          </div>
        </div>
        <div class="stat-card cost-card">
          <div class="stat-label">{{ t('finance.totalCosts') }}</div>
          <div class="stat-value">{{ money(totalCosts) }}</div>
          <div class="stat-meta">{{ t('finance.costBreakdown') }}</div>
        </div>
        <div class="stat-card profit-card">
          <div class="stat-label">{{ t('finance.netProfit') }}</div>
          <div class="stat-value">{{ money(netProfit) }}</div>
          <div class="stat-meta">{{ profitMargin }}% {{ t('finance.margin') }}</div>
        </div>
        <div class="stat-card">
          <div class="stat-label">{{ t('finance.avgOrderValue') }}</div>
          <div class="stat-value">{{ money(revenueMetrics.avgOrderValue) }}</div>
          <div class="stat-meta">{{ t('finance.perOrderRevenue') }}</div>
        </div>
      </div>

      <!-- Monthly Revenue vs Cost Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 class="card-title">{{ t('finance.revenueVsCosts.title') }}</h3>
          <div class="chart-legend">
            <span class="legend-item"><span class="legend-dot revenue-color" aria-hidden="true"></span>{{ t('finance.revenueVsCosts.revenue') }}</span>
            <span class="legend-item"><span class="legend-dot cost-color" aria-hidden="true"></span>{{ t('finance.revenueVsCosts.costs') }}</span>
          </div>
        </div>
        <div class="chart-container">
          <div class="bar-chart" role="img" :aria-label="revenueChartLabel">
            <div class="y-axis" aria-hidden="true">
              <span v-for="tick in revenueAxis.ticks" :key="tick.value">{{ tick.label }}</span>
            </div>
            <div class="chart-area">
              <div v-for="row in revenueRows" :key="row.month" class="bar-group-revenue">
                <div class="revenue-bars">
                  <div class="revenue-bar" :style="{ height: row.revenueHeight + '%' }" :title="row.revenueTitle"></div>
                  <div class="cost-bar" :style="{ height: row.costHeight + '%' }" :title="row.costTitle"></div>
                </div>
                <span class="bar-label">{{ row.label }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Monthly Cost Flow Chart -->
      <div class="card chart-card">
        <div class="card-header">
          <h3 id="cost-flow-title" class="card-title">{{ t('finance.monthlyCostFlow.title') }}</h3>
          <div class="chart-legend">
            <span v-for="type in COST_TYPES" :key="type" class="legend-item">
              <span class="legend-dot" :class="type" aria-hidden="true"></span>{{ t(`finance.monthlyCostFlow.${type}`) }}
            </span>
          </div>
        </div>
        <div class="chart-container">
          <p id="cost-flow-hint" class="sr-only">{{ t('finance.chartCostSummary') }}</p>
          <div class="bar-chart" role="group" aria-labelledby="cost-flow-title" aria-describedby="cost-flow-hint">
            <div class="y-axis" aria-hidden="true">
              <span v-for="tick in costAxis.ticks" :key="tick.value">{{ tick.label }}</span>
            </div>
            <div class="chart-area">
              <div v-for="row in costRows" :key="row.month" class="bar-group">
                <button
                  type="button"
                  class="stacked-bar"
                  :aria-label="row.ariaLabel"
                  @click="showCostDetail(row.data)"
                >
                  <span
                    v-for="segment in row.segments"
                    :key="segment.type"
                    class="bar-segment"
                    :class="segment.type"
                    :style="{ height: segment.height + '%' }"
                    :title="segment.title"
                  ></span>
                </button>
                <span class="bar-label" aria-hidden="true">{{ row.label }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="two-column-grid">
        <!-- Category Spending Breakdown -->
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('finance.categorySpending.title') }}</h3>
          </div>
          <div class="category-list">
            <div v-for="category in categoryRows" :key="category.category" class="category-item">
              <div class="category-info">
                <div class="category-name">{{ category.label }}</div>
                <div class="category-amount">{{ category.amountText }}</div>
              </div>
              <div class="category-bar-container" aria-hidden="true">
                <div class="category-bar" :style="{ width: category.percentage + '%' }"></div>
              </div>
              <div class="category-meta">
                <span class="percentage">{{ category.percentage }}% {{ t('finance.categorySpending.ofTotal') }}</span>
                <span class="change" :class="{ positive: category.change > 0, negative: category.change < 0 }">
                  {{ category.changeText }}
                  <span class="sr-only">{{ t('finance.changeVsPrevious') }}</span>
                </span>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Transactions -->
        <div class="card transactions-card">
          <div class="card-header">
            <h3 class="card-title">{{ t('finance.transactions.title') }}</h3>
          </div>
          <div class="transactions-table-container">
            <table class="transactions-table">
              <thead>
                <tr>
                  <th scope="col">{{ t('finance.transactions.id') }}</th>
                  <th scope="col">{{ t('finance.transactions.description') }}</th>
                  <th scope="col">{{ t('finance.transactions.vendor') }}</th>
                  <th scope="col">{{ t('finance.transactions.date') }}</th>
                  <th scope="col" class="text-right">{{ t('finance.transactions.amount') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="transaction in transactionRows"
                  :key="transaction.id"
                  class="clickable-row"
                  @click="openTransaction(transaction)"
                >
                  <td class="transaction-id">
                    <button
                      type="button"
                      class="link-button"
                      :aria-label="t('finance.transactions.viewDetails', { id: transaction.id })"
                      @click.stop="openTransaction(transaction)"
                    >{{ transaction.id }}</button>
                  </td>
                  <td class="transaction-description">{{ transaction.description }}</td>
                  <td class="transaction-vendor">{{ transaction.vendor }}</td>
                  <td class="transaction-date">{{ transaction.dateText }}</td>
                  <td class="transaction-amount text-right">{{ transaction.amountText }}</td>
                </tr>
                <tr v-if="transactionRows.length === 0">
                  <td colspan="5" class="empty-row">{{ t('finance.transactions.empty') }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <CostDetailModal
      :is-open="showCostModal"
      :cost-data="selectedCostData"
      @close="showCostModal = false"
    />

    <BaseModal
      :open="selectedTransaction !== null"
      :title="selectedTransaction ? t('finance.transactions.detailTitle', { id: selectedTransaction.id }) : ''"
      @close="selectedTransaction = null"
    >
      <dl v-if="selectedTransaction" class="transaction-details">
        <div class="detail-row">
          <dt>{{ t('finance.transactions.description') }}</dt>
          <dd>{{ selectedTransaction.description }}</dd>
        </div>
        <div class="detail-row">
          <dt>{{ t('finance.transactions.vendor') }}</dt>
          <dd>{{ selectedTransaction.vendor }}</dd>
        </div>
        <div class="detail-row">
          <dt>{{ t('finance.transactions.date') }}</dt>
          <dd>{{ selectedTransaction.dateText }}</dd>
        </div>
        <div v-if="selectedTransaction.categoryLabel" class="detail-row">
          <dt>{{ t('finance.transactions.category') }}</dt>
          <dd>{{ selectedTransaction.categoryLabel }}</dd>
        </div>
        <div v-if="selectedTransaction.typeLabel" class="detail-row">
          <dt>{{ t('finance.transactions.type') }}</dt>
          <dd>{{ selectedTransaction.typeLabel }}</dd>
        </div>
        <div v-if="selectedTransaction.warehouse" class="detail-row">
          <dt>{{ t('finance.transactions.warehouse') }}</dt>
          <dd>{{ selectedTransaction.warehouse }}</dd>
        </div>
        <div class="detail-row detail-amount">
          <dt>{{ t('finance.transactions.amount') }}</dt>
          <dd>{{ selectedTransaction.amountText }}</dd>
        </div>
      </dl>
    </BaseModal>
  </div>
</template>

<script>
import { ref, shallowRef, computed, onMounted, onBeforeUnmount } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyCompact } from '../utils/currency'
import { formatDate, monthKey, DATE_SHORT } from '../utils/date'
import CostDetailModal from '../components/CostDetailModal.vue'
import BaseModal from '../components/BaseModal.vue'

// /api/spending/monthly labels months with English abbreviations.
const MONTH_ABBR = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const COST_TYPES = ['procurement', 'operational', 'labor', 'overhead']
const AXIS_STEPS = 4

const SPENDING_CATEGORY_KEYS = {
  'Raw Materials': 'spendingCategories.rawMaterials',
  'Components': 'spendingCategories.components',
  'Equipment': 'spendingCategories.equipment',
  'Consumables': 'spendingCategories.consumables',
  'Operational': 'finance.transactionCategories.operational',
  'Labor': 'finance.transactionCategories.labor',
  'Overhead': 'finance.transactionCategories.overhead',
  'Widgets': 'finance.transactionCategories.widgets'
}

const TRANSACTION_TYPE_KEYS = {
  'Purchase': 'finance.transactionTypes.purchase',
  'Operational': 'finance.transactionTypes.operational',
  'Overhead': 'finance.transactionTypes.overhead'
}

// Rounds a step up to 1, 2, 2.5 or 5 times a power of ten so axis ticks are readable.
function niceStep(raw) {
  if (!(raw > 0)) return 1
  const power = Math.pow(10, Math.floor(Math.log10(raw)))
  const fraction = raw / power
  const nice = fraction <= 1 ? 1 : fraction <= 2 ? 2 : fraction <= 2.5 ? 2.5 : fraction <= 5 ? 5 : 10
  return nice * power
}

const monthTotal = (m) => COST_TYPES.reduce((sum, type) => sum + (Number(m[type]) || 0), 0)

export default {
  name: 'Spending',
  components: {
    CostDetailModal,
    BaseModal
  },
  setup() {
    const { t, currentLocale, currentCurrency } = useI18n()
    const { selectedPeriod } = useFilters()

    const loading = ref(true)
    const error = ref(null)
    // Raw API payloads are replaced wholesale, never mutated: shallowRef avoids deep proxies.
    const allMonthlySpending = shallowRef([])
    const allCategorySpending = shallowRef([])
    const allTransactions = shallowRef([])
    const monthlyTrends = shallowRef([])
    const summaryData = shallowRef({})

    const showCostModal = ref(false)
    const selectedCostData = ref(null)
    const selectedTransaction = ref(null)

    const money = (usd) => formatCurrency(usd, currentCurrency.value)
    const axisMoney = (usd) => formatCurrencyCompact(usd, currentCurrency.value)

    const monthLabels = computed(() => MONTH_ABBR.map(abbr => t(`months.${abbr.toLowerCase()}`)))

    const monthLabel = (abbr) => {
      const index = MONTH_ABBR.indexOf(abbr)
      return index >= 0 ? monthLabels.value[index] : abbr
    }

    const translateCategory = (category) => {
      const key = SPENDING_CATEGORY_KEYS[category]
      return key ? t(key) : category
    }

    // Selected month as an index 0-11, or null for "all".
    const selectedMonthIndex = computed(() => {
      const key = monthKey(selectedPeriod.value)
      if (selectedPeriod.value === 'all' || !key) return null
      return Number(key.slice(5, 7)) - 1
    })

    const filteredMonthlySpending = computed(() => {
      if (selectedMonthIndex.value === null) return allMonthlySpending.value
      const abbr = MONTH_ABBR[selectedMonthIndex.value]
      return allMonthlySpending.value.filter(m => m.month === abbr)
    })

    const summary = computed(() => {
      if (filteredMonthlySpending.value.length === 0) return summaryData.value
      const totals = filteredMonthlySpending.value.reduce((acc, m) => ({
        procurement: acc.procurement + m.procurement,
        operational: acc.operational + m.operational,
        labor: acc.labor + m.labor,
        overhead: acc.overhead + m.overhead
      }), { procurement: 0, operational: 0, labor: 0, overhead: 0 })
      return {
        total_procurement_cost: totals.procurement,
        total_operational_cost: totals.operational,
        total_labor_cost: totals.labor,
        total_overhead: totals.overhead
      }
    })

    // Revenue comes from /api/reports/monthly-trends ({ month: 'YYYY-MM', order_count, revenue }),
    // bucketed on the month string itself so no timezone shifts an order between months.
    const trendsForPeriod = computed(() => {
      if (selectedPeriod.value === 'all') return monthlyTrends.value
      const key = monthKey(selectedPeriod.value)
      return monthlyTrends.value.filter(row => monthKey(row.month) === key)
    })

    const revenueMetrics = computed(() => {
      let totalRevenue = 0
      let orderCount = 0
      for (const row of trendsForPeriod.value) {
        totalRevenue += Number(row.revenue) || 0
        orderCount += Number(row.order_count) || 0
      }
      return {
        totalRevenue,
        orderCount,
        avgOrderValue: orderCount > 0 ? totalRevenue / orderCount : 0
      }
    })

    const totalCosts = computed(() => (
      (summary.value.total_procurement_cost || 0) +
      (summary.value.total_operational_cost || 0) +
      (summary.value.total_labor_cost || 0) +
      (summary.value.total_overhead || 0)
    ))

    const netProfit = computed(() => revenueMetrics.value.totalRevenue - totalCosts.value)

    const profitMargin = computed(() => {
      if (revenueMetrics.value.totalRevenue === 0) return 0
      return ((netProfit.value / revenueMetrics.value.totalRevenue) * 100).toFixed(1)
    })

    // Revenue vs costs per calendar month (Jan-Dec).
    const monthlyRevenue = computed(() => {
      const rows = MONTH_ABBR.map(month => ({ month, revenue: 0, costs: 0 }))
      for (const trend of monthlyTrends.value) {
        const key = monthKey(trend.month)
        if (!key) continue
        const index = Number(key.slice(5, 7)) - 1
        if (index >= 0 && index < 12) rows[index].revenue += Number(trend.revenue) || 0
      }
      for (const spending of allMonthlySpending.value) {
        const index = MONTH_ABBR.indexOf(spending.month)
        if (index >= 0) rows[index].costs = monthTotal(spending)
      }
      return rows
    })

    const buildAxis = (max) => {
      const step = niceStep(max / AXIS_STEPS)
      const axisMax = step * AXIS_STEPS
      const ticks = []
      for (let i = AXIS_STEPS; i >= 0; i--) {
        const value = step * i
        ticks.push({ value, label: axisMoney(value) })
      }
      return { max: axisMax, ticks }
    }

    const revenueAxis = computed(() => {
      const max = Math.max(0, ...monthlyRevenue.value.map(m => Math.max(m.revenue, m.costs)))
      return buildAxis(max)
    })

    const costAxis = computed(() => {
      const max = Math.max(0, ...allMonthlySpending.value.map(monthTotal))
      return buildAxis(max)
    })

    const pct = (value, max) => (max > 0 ? (value / max) * 100 : 0)

    const revenueRows = computed(() => {
      const revenueName = t('finance.revenueVsCosts.revenue')
      const costName = t('finance.revenueVsCosts.costs')
      return monthlyRevenue.value.map((m, index) => {
        const revenue = money(m.revenue)
        const costs = money(m.costs)
        return {
          month: m.month,
          label: monthLabels.value[index],
          revenueText: revenue,
          costsText: costs,
          revenueHeight: pct(m.revenue, revenueAxis.value.max),
          costHeight: pct(m.costs, revenueAxis.value.max),
          revenueTitle: t('finance.valueLabel', { label: revenueName, value: revenue }),
          costTitle: t('finance.valueLabel', { label: costName, value: costs })
        }
      })
    })

    const revenueChartLabel = computed(() => {
      const summaryText = revenueRows.value
        .map(row => t('finance.chartRevenueMonth', { month: row.label, revenue: row.revenueText, costs: row.costsText }))
        .join('; ')
      return t('finance.chartRevenueSummary', { summary: summaryText })
    })

    const costRows = computed(() => allMonthlySpending.value.map(m => {
      const label = monthLabel(m.month)
      const segments = COST_TYPES.map(type => ({
        type,
        height: pct(m[type], costAxis.value.max),
        title: t('finance.valueLabel', { label: t(`finance.monthlyCostFlow.${type}`), value: money(m[type]) })
      }))
      return {
        month: m.month,
        label,
        data: m,
        segments,
        ariaLabel: t('finance.chartCostMonth', {
          month: label,
          total: money(monthTotal(m)),
          breakdown: segments.map(s => s.title).join(', ')
        })
      }
    }))

    const categoryRows = computed(() => allCategorySpending.value.map(c => ({
      ...c,
      label: translateCategory(c.category),
      amountText: money(c.amount),
      changeText: `${c.change > 0 ? '+' : ''}${c.change}%`
    })))

    const transactionRows = computed(() => {
      const key = selectedPeriod.value === 'all' ? null : monthKey(selectedPeriod.value)
      const source = key
        ? allTransactions.value.filter(tx => monthKey(tx.date) === key)
        : allTransactions.value
      return source.map(tx => ({
        ...tx,
        dateText: formatDate(tx.date, currentLocale.value, DATE_SHORT, t('common.notAvailable')),
        amountText: money(tx.amount),
        categoryLabel: tx.category ? translateCategory(tx.category) : '',
        typeLabel: tx.type ? (TRANSACTION_TYPE_KEYS[tx.type] ? t(TRANSACTION_TYPE_KEYS[tx.type]) : tx.type) : ''
      }))
    })

    let controller = null

    const loadData = async () => {
      controller?.abort()
      controller = new AbortController()
      const { signal } = controller
      loading.value = true
      error.value = null
      try {
        const [summaryRes, monthlyRes, categoryRes, transactionsRes, trendsRes] = await Promise.all([
          api.getSpendingSummary({ signal }),
          api.getMonthlySpending({ signal }),
          api.getCategorySpending({ signal }),
          api.getTransactions({ signal }),
          api.getMonthlyTrends({}, { signal })
        ])
        summaryData.value = summaryRes || {}
        allMonthlySpending.value = Array.isArray(monthlyRes) ? monthlyRes : []
        allCategorySpending.value = Array.isArray(categoryRes) ? categoryRes : []
        allTransactions.value = Array.isArray(transactionsRes) ? transactionsRes : []
        monthlyTrends.value = Array.isArray(trendsRes) ? trendsRes : []
      } catch (err) {
        if (isAbortError(err)) return
        console.error('Failed to load financial data:', err)
        error.value = describeApiError(err)
      } finally {
        if (!signal.aborted) loading.value = false
      }
    }

    const openTransaction = (transaction) => {
      selectedTransaction.value = transaction
    }

    const showCostDetail = (monthData) => {
      selectedCostData.value = monthData
      showCostModal.value = true
    }

    onMounted(loadData)
    onBeforeUnmount(() => controller?.abort())

    return {
      t,
      COST_TYPES,
      loading,
      error,
      loadData,
      money,
      revenueMetrics,
      totalCosts,
      netProfit,
      profitMargin,
      revenueAxis,
      revenueRows,
      revenueChartLabel,
      costAxis,
      costRows,
      categoryRows,
      transactionRows,
      showCostModal,
      selectedCostData,
      showCostDetail,
      selectedTransaction,
      openTransaction
    }
  }
}
</script>

<style scoped>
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

.retry-button:focus-visible,
.stacked-bar:focus-visible,
.link-button:focus-visible {
  outline: 2px solid #2563eb;
  outline-offset: 2px;
}

.chart-card {
  margin-bottom: 1.75rem;
}

.chart-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.5rem;
  font-size: 0.875rem;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: #64748b;
}

.legend-dot {
  width: 12px;
  height: 12px;
  border-radius: 3px;
}

.legend-dot.procurement { background: #3b82f6; }
.legend-dot.operational { background: #8b5cf6; }
.legend-dot.labor { background: #10b981; }
.legend-dot.overhead { background: #f59e0b; }
.legend-dot.revenue-color { background: #0f172a; }
.legend-dot.cost-color { background: #ef4444; }

.stats-grid-finance {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(240px, 100%), 1fr));
  gap: 1.5rem;
  margin-bottom: 2rem;
}

.revenue-card {
  border-left: 4px solid #0f172a;
}

.cost-card {
  border-left: 4px solid #ef4444;
}

.profit-card {
  border-left: 4px solid #3b82f6;
}

.stat-meta {
  margin-top: 0.5rem;
  font-size: 0.813rem;
  color: #64748b;
}

.bar-group-revenue {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.revenue-bars {
  width: 100%;
  max-width: 80px;
  display: flex;
  gap: 6px;
  justify-content: center;
  align-items: flex-end;
  height: 100%;
  padding-bottom: 2rem;
}

.revenue-bar, .cost-bar {
  width: 50%;
  max-width: 30px;
  border-radius: 6px 6px 0 0;
  transition: height 0.3s ease;
  min-height: 4px;
}

.revenue-bar {
  background: #0f172a;
}

.cost-bar {
  background: #ef4444;
}

.revenue-bar:hover, .cost-bar:hover {
  opacity: 0.8;
}

.chart-container {
  padding: 1.5rem 0;
  overflow-x: auto;
}

.bar-chart {
  display: flex;
  gap: 1.5rem;
  height: 350px;
  min-width: 560px;
}

.y-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding-right: 1rem;
  font-size: 0.75rem;
  color: #64748b;
  white-space: nowrap;
  border-right: 1px solid #e2e8f0;
}

.chart-area {
  flex: 1;
  display: flex;
  align-items: flex-end;
  justify-content: space-around;
  gap: 0.5rem;
}

.bar-group {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex: 1;
  height: 100%;
}

.stacked-bar {
  width: 100%;
  max-width: 60px;
  display: flex;
  flex-direction: column-reverse;
  align-items: stretch;
  height: 100%;
  padding: 0 0 2rem;
  margin: 0;
  background: none;
  border: 0;
  border-radius: 6px;
  font: inherit;
  cursor: pointer;
  transition: opacity 0.2s ease;
}

.stacked-bar:hover {
  opacity: 0.85;
}

.bar-segment {
  width: 100%;
  transition: height 0.3s ease;
  display: block;
}

.bar-segment:first-child {
  border-radius: 0 0 6px 6px;
}

.bar-segment:last-child {
  border-radius: 6px 6px 0 0;
}

.bar-segment.procurement { background: #3b82f6; }
.bar-segment.operational { background: #8b5cf6; }
.bar-segment.labor { background: #10b981; }
.bar-segment.overhead { background: #f59e0b; }

.bar-segment:hover {
  opacity: 0.8;
}

.bar-label {
  margin-top: 0.5rem;
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
}

.two-column-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(450px, 100%), 1fr));
  gap: 1.75rem;
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
}

.category-item {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.category-info {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.category-name {
  font-weight: 600;
  color: #0f172a;
}

.category-amount {
  font-weight: 700;
  color: #2563eb;
  font-size: 1.125rem;
}

.category-bar-container {
  width: 100%;
  height: 8px;
  background: #f1f5f9;
  border-radius: 4px;
  overflow: hidden;
}

.category-bar {
  height: 100%;
  background: linear-gradient(90deg, #3b82f6 0%, #2563eb 100%);
  border-radius: 4px;
  transition: width 0.6s ease;
}

.category-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
}

.percentage {
  color: #64748b;
}

.change {
  font-weight: 600;
}

.change.positive {
  color: #059669;
}

.change.negative {
  color: #dc2626;
}

.transactions-card {
  display: flex;
  flex-direction: column;
}

.transactions-table-container {
  overflow-x: auto;
  overflow-y: auto;
  max-height: 400px;
}

.transactions-table {
  width: 100%;
  border-collapse: collapse;
}

.transactions-table thead {
  position: sticky;
  top: 0;
  background: #f8fafc;
  z-index: 1;
}

.transactions-table th {
  text-align: left;
  padding: 0.625rem 0.75rem;
  font-weight: 600;
  color: #475569;
  font-size: 0.75rem;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  border-bottom: 1px solid #e2e8f0;
}

.transactions-table th.text-right {
  text-align: right;
}

.transactions-table td {
  padding: 0.75rem 0.75rem;
  border-bottom: 1px solid #f1f5f9;
  font-size: 0.875rem;
}

.transactions-table tbody tr {
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.transactions-table tbody tr:hover {
  background: #f8fafc;
}

.transactions-table tbody tr.clickable-row:hover {
  background: #eff6ff;
}

.transaction-id {
  color: #475569;
  font-weight: 500;
  font-family: 'Monaco', 'Courier New', monospace;
  font-size: 0.813rem;
}

.transaction-description {
  color: #0f172a;
  font-weight: 500;
}

.transaction-vendor {
  color: #64748b;
}

.transaction-date {
  color: #64748b;
  font-size: 0.813rem;
  white-space: nowrap;
}

.transaction-amount {
  font-weight: 700;
  color: #0f172a;
}

.text-right {
  text-align: right;
}

.link-button {
  padding: 0;
  background: none;
  border: 0;
  border-radius: 2px;
  color: #1d4ed8;
  font: inherit;
  text-decoration: underline;
  text-underline-offset: 2px;
  cursor: pointer;
  white-space: nowrap;
}

.empty-row {
  text-align: center;
  color: #64748b;
  padding: 1.5rem 0.75rem;
}

.transaction-details {
  margin: 0;
  display: flex;
  flex-direction: column;
}

.detail-row {
  display: grid;
  grid-template-columns: minmax(7rem, 35%) 1fr;
  gap: 1rem;
  padding: 0.75rem 0;
  border-bottom: 1px solid #e2e8f0;
}

.detail-row:last-child {
  border-bottom: 0;
}

.detail-row dt {
  color: #64748b;
  font-size: 0.875rem;
  font-weight: 500;
}

.detail-row dd {
  margin: 0;
  color: #0f172a;
  font-size: 0.938rem;
  overflow-wrap: anywhere;
}

.detail-amount dd {
  font-weight: 700;
  font-size: 1.125rem;
}
</style>

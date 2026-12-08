<template>
  <div class="dashboard">
    <div class="page-header">
      <h2>{{ t('dashboard.title') }}</h2>
      <span class="refresh-indicator" role="status">{{ refreshing && loaded ? t('dashboard.updating') : '' }}</span>
    </div>

    <div v-if="error" class="error dashboard-error" role="alert">
      <p class="error-title">{{ t('dashboard.loadError') }}</p>
      <p class="error-detail">{{ t(error.key, error.params) }}</p>
      <button type="button" class="retry-button" @click="loadData">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div
      v-else
      class="dashboard-content"
      :class="{ 'is-refreshing': refreshing }"
      :aria-busy="refreshing ? 'true' : 'false'"
    >
      <!-- Key Performance Indicators -->
      <div class="kpi-section">
        <h3 class="section-title">{{ t('dashboard.kpi.title') }}</h3>
        <div class="kpi-grid">
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.inventoryTurnover') }}</span>
            </div>
            <div class="kpi-value">4.2</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 4.5 (-6.67%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" style="width: 93.33%"></div>
            </div>
          </div>

          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.ordersFulfilled') }}</span>
            </div>
            <div class="kpi-value">{{ ordersData.fulfilled }}</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: {{ ordersData.goal }} ({{ ordersFulfilledPct }}%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" :style="{ width: ordersFulfilledPct + '%' }"></div>
            </div>
          </div>

          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.orderFillRate') }}</span>
            </div>
            <div class="kpi-value">{{ fillRate }}%</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 95% ({{ fillRateKpi.deltaText }}%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress success" :style="{ width: fillRateKpi.widthPct + '%' }"></div>
            </div>
          </div>

          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t(loadedFilters.period === 'all' ? 'dashboard.kpi.revenueYTD' : 'dashboard.kpi.revenueMTD') }}</span>
            </div>
            <div class="kpi-value">{{ revenueKpi.valueText }}</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: {{ revenueKpi.goalText }} ({{ revenueKpi.deltaText }}%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" :style="{ width: revenueKpi.widthPct + '%' }"></div>
            </div>
          </div>

          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.avgProcessingTime') }}</span>
            </div>
            <div class="kpi-value">2.8</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 3.0 (-6.67%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress success" style="width: 93.33%"></div>
            </div>
          </div>
        </div>
      </div>

      <!-- Summary Section -->
      <div class="summary-section">
        <h3 class="section-title">{{ t('dashboard.summary.title') }}</h3>
      </div>

      <!-- Charts Grid -->
      <div class="charts-grid">
        <!-- Order Health Dashboard -->
        <div class="card chart-card">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.orderHealth.title') }}</h3>
          </div>
          <div class="chart-content">
            <div class="order-health-container">
              <!-- Left: Donut Chart -->
              <div class="order-health-chart">
                <svg viewBox="0 0 200 200" class="donut-svg-compact" role="img" :aria-label="donutAriaLabel">
                  <circle cx="100" cy="100" r="65" fill="none" stroke="#e2e8f0" stroke-width="25"/>
                  <circle
                    v-for="seg in donutSegments"
                    :key="seg.key"
                    cx="100" cy="100" r="65" fill="none"
                    :stroke="seg.color" stroke-width="25"
                    :stroke-dasharray="`${seg.length} ${DONUT_CIRCUMFERENCE}`"
                    :stroke-dashoffset="-seg.offset"
                    transform="rotate(-90 100 100)"
                  />
                  <text x="100" y="90" text-anchor="middle" class="donut-center-label">{{ t('dashboard.orderHealth.total') }}</text>
                  <text x="100" y="120" text-anchor="middle" class="donut-center-value">{{ orderHealthMetrics.totalOrders }}</text>
                </svg>
                <ul class="donut-legend-compact">
                  <li v-for="seg in donutSegments" :key="seg.key" class="legend-item-compact">
                    <span class="legend-dot" :style="{ background: seg.color }" aria-hidden="true"></span>
                    <span class="legend-text">
                      <span class="legend-label">{{ seg.label }}</span>
                      <span class="legend-count">{{ seg.count }} ({{ seg.percentText }}%)</span>
                    </span>
                  </li>
                </ul>
              </div>

              <!-- Right: Health Metrics -->
              <div class="order-health-metrics">
                <div class="health-metric">
                  <div class="health-metric-label">{{ t('dashboard.orderHealth.revenue') }}</div>
                  <div class="health-metric-value">{{ formatCurrency(orderHealthMetrics.totalValue, selectedCurrency) }}</div>
                </div>
                <div class="health-metric">
                  <div class="health-metric-label">{{ t('dashboard.orderHealth.avgOrderValue') }}</div>
                  <div class="health-metric-value">{{ formatCurrency(orderHealthMetrics.avgOrderValue, selectedCurrency) }}</div>
                </div>
                <div class="health-metric">
                  <div class="health-metric-label">{{ t('dashboard.orderHealth.onTimeRate') }}</div>
                  <div class="health-metric-value" :class="onTimeClass">
                    {{ orderHealthMetrics.onTimeRate.toFixed(1) }}%
                  </div>
                </div>
                <div class="health-metric">
                  <div class="health-metric-label">{{ t('dashboard.orderHealth.avgFulfillmentDays') }}</div>
                  <div class="health-metric-value">{{ orderHealthMetrics.avgFulfillmentDays.toFixed(1) }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Inventory by Category -->
        <div class="card chart-card">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.inventoryValue.title') }}</h3>
          </div>
          <div class="chart-content">
            <div class="horizontal-bar-chart" v-if="categoryRows.length > 0">
              <div v-for="cat in categoryRows" :key="cat.category" class="h-bar-item">
                <div class="h-bar-label">{{ cat.label }}</div>
                <div class="h-bar-container">
                  <div class="h-bar" :style="{ width: cat.widthPct + '%', background: cat.color }">
                    <span class="h-bar-value">{{ cat.valueText }}</span>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="no-data">{{ t('dashboard.inventoryShortages.noData') }}</div>
          </div>
        </div>

        <!-- Inventory Shortages -->
        <div class="card chart-card full-width">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.inventoryShortages.title') }} ({{ backlogRows.length }})</h3>
          </div>
          <div v-if="backlogRows.length === 0" class="no-backlog">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" class="success-icon" aria-hidden="true" focusable="false">
              <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clip-rule="evenodd" />
            </svg>
            <p class="no-backlog-text">{{ t('dashboard.inventoryShortages.noShortages') }}</p>
          </div>
          <div v-else class="table-container">
            <table>
              <thead>
                <tr>
                  <th scope="col">{{ t('dashboard.inventoryShortages.orderId') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.sku') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.itemName') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.quantityNeeded') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.quantityAvailable') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.shortage') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.daysDelayed') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.priority') }}</th>
                  <th scope="col">{{ t('dashboard.inventoryShortages.actions') }}</th>
                </tr>
              </thead>
              <tbody>
                <!-- The row click is a mouse shortcut; the Order ID button is the keyboard/AT trigger -->
                <tr
                  v-for="row in backlogRows"
                  :key="row.item.id"
                  class="clickable-row"
                  @click="showBacklogDetail(row.item)"
                >
                  <td>
                    <button
                      type="button"
                      class="row-link"
                      :aria-label="row.detailsLabel"
                      @click.stop="showBacklogDetail(row.item)"
                    >
                      <strong>{{ row.item.order_id }}</strong>
                    </button>
                  </td>
                  <td><strong>{{ row.item.item_sku }}</strong></td>
                  <td>{{ row.itemName }}</td>
                  <td>{{ row.item.quantity_needed }}</td>
                  <td>{{ row.item.quantity_available }}</td>
                  <td>
                    <span class="badge danger">
                      {{ row.shortage }} {{ t('dashboard.inventoryShortages.unitsShort') }}
                    </span>
                  </td>
                  <td>
                    <span :class="['delay', row.delayClass]">
                      {{ row.item.days_delayed }} {{ t('dashboard.inventoryShortages.days') }}
                    </span>
                  </td>
                  <td>
                    <span :class="['badge', row.item.priority]">
                      {{ row.priorityLabel }}
                    </span>
                  </td>
                  <td @click.stop>
                    <button
                      v-if="!row.item.purchase_order_id"
                      type="button"
                      class="po-button create"
                      :aria-label="row.poLabel"
                      @click="openPOModal(row.item)"
                    >
                      {{ t('dashboard.inventoryShortages.createPO') }}
                    </button>
                    <button
                      v-else
                      type="button"
                      class="po-button view"
                      :aria-label="row.poLabel"
                      @click="viewPO(row.item)"
                    >
                      {{ t('dashboard.inventoryShortages.viewPO') }}
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Top Products Table -->
        <div class="card chart-card full-width">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.topProducts.title') }}</h3>
          </div>
          <div class="table-container">
            <table>
              <thead>
                <tr>
                  <th scope="col">{{ t('dashboard.topProducts.product') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.sku') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.category') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.unitsOrdered') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.revenue') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.firstOrder') }}</th>
                  <th scope="col">{{ t('dashboard.topProducts.stockStatus') }}</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="row in topProductRows"
                  :key="row.product.sku"
                  class="clickable-row"
                  @click="showProductDetail(row.product)"
                >
                  <td>
                    <button
                      type="button"
                      class="row-link"
                      :aria-label="row.detailsLabel"
                      @click.stop="showProductDetail(row.product)"
                    >
                      <strong>{{ row.name }}</strong>
                    </button>
                  </td>
                  <td>{{ row.product.sku }}</td>
                  <td>{{ row.categoryLabel }}</td>
                  <td>{{ row.product.unitsOrdered }}</td>
                  <td><strong>{{ row.revenueText }}</strong></td>
                  <td>{{ row.firstOrderText }}</td>
                  <td>
                    <span :class="['badge', row.stockBadge]">
                      {{ row.stockLabel }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>

    <ProductDetailModal
      :is-open="showProductModal"
      :product="selectedProduct"
      @close="showProductModal = false"
    />

    <BacklogDetailModal
      :is-open="showBacklogModal"
      :backlog-item="selectedBacklogItem"
      @close="showBacklogModal = false"
    />

    <PurchaseOrderModal
      :is-open="showPOModal"
      :backlog-item="selectedBacklogForPO"
      :mode="poModalMode"
      @close="showPOModal = false"
      @po-created="handlePOCreated"
    />
  </div>
</template>

<script>
import { ref, shallowRef, onMounted, onBeforeUnmount, computed, watch } from 'vue'
import { api, isAbortError, describeApiError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrency, formatCurrencyCompact } from '../utils/currency'
import { formatDate, DATE_SHORT } from '../utils/date'
import ProductDetailModal from '../components/ProductDetailModal.vue'
import BacklogDetailModal from '../components/BacklogDetailModal.vue'
import PurchaseOrderModal from '../components/PurchaseOrderModal.vue'

// 2 * PI * r for the r=65 donut ring
const DONUT_CIRCUMFERENCE = 2 * Math.PI * 65

const STATUS_SEGMENTS = [
  { key: 'delivered', color: '#10b981' },
  { key: 'shipped', color: '#3b82f6' },
  { key: 'processing', color: '#f59e0b' },
  { key: 'backordered', color: '#ef4444' }
]

const CATEGORY_KEYS = {
  'Circuit Boards': 'categories.circuitBoards',
  'Sensors': 'categories.sensors',
  'Actuators': 'categories.actuators',
  'Controllers': 'categories.controllers',
  'Power Supplies': 'categories.powerSupplies'
}

const PRIORITY_KEYS = { high: 'priority.high', medium: 'priority.medium', low: 'priority.low' }

const STOCK_LEVELS = {
  'In Stock': { key: 'status.inStock', badge: 'success' },
  'Low Stock': { key: 'status.lowStock', badge: 'warning' },
  'Unknown': { key: 'dashboard.topProducts.unknown', badge: 'danger' }
}

// Shape of GET /api/dashboard/order-stats; used before the first response
// and to fill any field the server omits.
const EMPTY_STATS = {
  status_counts: { delivered: 0, shipped: 0, processing: 0, backordered: 0 },
  total_orders: 0,
  total_value: 0,
  avg_order_value: 0,
  on_time_rate: 0,
  avg_fulfillment_days: 0,
  monthly_order_counts: [],
  ordered_skus: [],
  products: []
}

export default {
  name: 'Dashboard',
  components: {
    ProductDetailModal,
    BacklogDetailModal,
    PurchaseOrderModal,
  },
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName } = useI18n()

    // `loaded` is true once any data has arrived; after that, filter changes
    // set `refreshing` and keep the current content on screen.
    const loaded = ref(false)
    const refreshing = ref(false)
    const error = ref(null) // { key, params } from describeApiError

    // API data is only ever replaced wholesale, so shallow refs are enough.
    const summary = shallowRef({})
    const stats = shallowRef(EMPTY_STATS)
    const inventoryItems = shallowRef([])
    const allBacklogItems = shallowRef([])

    // Modal state
    const showProductModal = ref(false)
    const selectedProduct = ref(null)
    const showBacklogModal = ref(false)
    const selectedBacklogItem = ref(null)
    const showPOModal = ref(false)
    const selectedBacklogForPO = ref(null)
    const poModalMode = ref('create')

    // Use shared filters
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    // Filters the on-screen data was loaded with. Derived values use these,
    // not the live selections, so content stays consistent while refreshing.
    const loadedFilters = shallowRef({ period: 'all', warehouse: 'all', category: 'all' })

    const ordersData = { fulfilled: 187, goal: 200 }
    const fillRate = 96.8

    const ordersFulfilledPct = ((ordersData.fulfilled / ordersData.goal) * 100).toFixed(2)

    const fillRateKpi = {
      deltaText: `${fillRate - 95 > 0 ? '+' : ''}${(fillRate - 95).toFixed(2)}`,
      widthPct: fillRate / 95 * 100
    }

    const revenueGoal = computed(() => {
      // $800K per month, so if looking at all months (12 months), goal is 12 * 800K = 9.6M
      const monthlyGoal = 800000
      return loadedFilters.value.period === 'all' ? monthlyGoal * 12 : monthlyGoal
    })

    const revenueKpi = computed(() => {
      const value = summary.value.total_orders_value || 0
      const goal = revenueGoal.value
      return {
        valueText: formatCurrency(Math.round(value), currentCurrency.value),
        goalText: formatCurrency(goal, currentCurrency.value),
        deltaText: `${value > goal ? '+' : ''}${((value / goal - 1) * 100).toFixed(1)}`,
        widthPct: Math.min(value / goal * 100, 100)
      }
    })

    const statusData = computed(() => ({ ...EMPTY_STATS.status_counts, ...stats.value.status_counts }))

    const orderHealthMetrics = computed(() => ({
      totalOrders: stats.value.total_orders || 0,
      totalValue: stats.value.total_value || 0,
      avgOrderValue: stats.value.avg_order_value || 0,
      onTimeRate: stats.value.on_time_rate || 0,
      avgFulfillmentDays: stats.value.avg_fulfillment_days || 0
    }))

    const onTimeClass = computed(() => {
      const rate = orderHealthMetrics.value.onTimeRate
      if (rate >= 90) return 'metric-good'
      if (rate >= 75) return 'metric-warning'
      return 'metric-bad'
    })

    const donutSegments = computed(() => {
      const counts = statusData.value
      const total = STATUS_SEGMENTS.reduce((sum, s) => sum + counts[s.key], 0)
      let offset = 0
      return STATUS_SEGMENTS.map(s => {
        const count = counts[s.key]
        const share = total > 0 ? count / total : 0
        const length = share * DONUT_CIRCUMFERENCE
        const segment = {
          key: s.key,
          color: s.color,
          label: t(`status.${s.key}`),
          count,
          percentText: (share * 100).toFixed(1),
          length,
          offset
        }
        offset += length
        return segment
      })
    })

    const donutAriaLabel = computed(() => t('dashboard.orderHealth.chartLabel', {
      total: orderHealthMetrics.value.totalOrders,
      parts: donutSegments.value
        .map(s => `${s.label} ${s.count} (${s.percentText}%)`)
        .join(t('dashboard.listSeparator'))
    }))

    const categoryLabel = (category) => (CATEGORY_KEYS[category] ? t(CATEGORY_KEYS[category]) : category)

    const categoryRows = computed(() => {
      // Only include inventory items that have orders in the selected period.
      // With no period selected (all), include every inventory item.
      const orderedSkus = new Set(stats.value.ordered_skus || [])
      const itemsToInclude = loadedFilters.value.period === 'all'
        ? inventoryItems.value
        : inventoryItems.value.filter(item => orderedSkus.has(item.sku))

      const categoryMap = new Map()
      for (const item of itemsToInclude) {
        const cat = item.category.toLowerCase()
        let entry = categoryMap.get(cat)
        if (!entry) {
          entry = { name: item.category, category: cat, value: 0, count: 0 }
          categoryMap.set(cat, entry)
        }
        entry.value += item.quantity_on_hand * item.unit_cost
        entry.count += 1
      }

      const rows = [...categoryMap.values()]
      const max = rows.length ? Math.max(...rows.map(c => c.value)) : 1
      const currency = currentCurrency.value
      return rows.map(c => ({
        ...c,
        label: categoryLabel(c.name),
        color: '#64748b', // single neutral slate color for all categories
        widthPct: c.value / max * 100,
        valueText: currency === 'JPY' ? formatCurrency(c.value, currency) : formatCurrencyCompact(c.value, currency)
      }))
    })

    const inventoryBySku = computed(() => new Map(inventoryItems.value.map(i => [i.sku, i])))

    const topProducts = computed(() => {
      const bySku = inventoryBySku.value
      const { warehouse, category } = loadedFilters.value
      const inventoryFiltered = warehouse !== 'all' || category !== 'all'
      const rows = []

      for (const p of stats.value.products || []) {
        const invItem = bySku.get(p.sku)
        // Skip products that don't match the current inventory filters
        // (e.g. when filtering by warehouse A, don't show products from warehouse B)
        if (!invItem && inventoryFiltered) continue
        rows.push({
          name: p.name,
          sku: p.sku,
          category: invItem?.category || 'Unknown',
          warehouse: invItem?.warehouse || 'Unknown',
          unitsOrdered: p.units_ordered,
          revenue: p.revenue,
          stockLevel: invItem ? (invItem.quantity_on_hand > invItem.reorder_point ? 'In Stock' : 'Low Stock') : 'Unknown',
          quantityOnHand: invItem?.quantity_on_hand,
          reorderPoint: invItem?.reorder_point,
          firstOrderDate: p.first_order_date
        })
      }

      // Earliest first order first (ISO strings compare correctly), then highest revenue; top 12
      return rows
        .sort((a, b) => {
          const dateA = a.firstOrderDate || '9999-12-31'
          const dateB = b.firstOrderDate || '9999-12-31'
          if (dateA !== dateB) return dateA < dateB ? -1 : 1
          return b.revenue - a.revenue
        })
        .slice(0, 12)
    })

    const topProductRows = computed(() => {
      const currency = currentCurrency.value
      const locale = currentLocale.value
      return topProducts.value.map(product => {
        const name = translateProductName(product.name)
        const stock = STOCK_LEVELS[product.stockLevel] || STOCK_LEVELS.Unknown
        return {
          product,
          name,
          detailsLabel: t('dashboard.topProducts.viewDetails', { name }),
          categoryLabel: product.category === 'Unknown'
            ? t('dashboard.topProducts.unknown')
            : categoryLabel(product.category),
          revenueText: formatCurrency(product.revenue, currency),
          firstOrderText: formatDate(product.firstOrderDate, locale, DATE_SHORT, '-'),
          stockBadge: stock.badge,
          stockLabel: t(stock.key)
        }
      })
    })

    // Backlog is filter-independent on the server; narrow it to the SKUs in the
    // warehouse/category-filtered inventory.
    const backlogItems = computed(() => {
      const { warehouse, category } = loadedFilters.value
      if (warehouse === 'all' && category === 'all') return allBacklogItems.value
      const validSkus = inventoryBySku.value
      return allBacklogItems.value.filter(b => validSkus.has(b.item_sku))
    })

    const backlogRows = computed(() => backlogItems.value.map(item => {
      const priorityKey = PRIORITY_KEYS[String(item.priority).toLowerCase()]
      return {
        item,
        itemName: translateProductName(item.item_name),
        shortage: Math.abs(item.quantity_needed - item.quantity_available),
        delayClass: item.days_delayed > 7 ? 'delay-high' : 'delay-medium',
        priorityLabel: priorityKey ? t(priorityKey) : item.priority,
        detailsLabel: t('dashboard.inventoryShortages.viewDetails', { id: item.order_id }),
        poLabel: t(
          item.purchase_order_id ? 'dashboard.inventoryShortages.viewPOFor' : 'dashboard.inventoryShortages.createPOFor',
          { id: item.order_id }
        )
      }
    }))

    // --- Loading -------------------------------------------------------------

    let controller = null
    let inventoryKey = null // warehouse|category the current inventory was loaded for
    let backlogLoaded = false

    const loadData = async () => {
      controller?.abort()
      const current = new AbortController()
      controller = current
      const { signal } = current

      const filters = getCurrentFilters()
      const requested = {
        period: selectedPeriod.value,
        warehouse: filters.warehouse,
        category: filters.category
      }
      // Inventory ignores period and status; backlog takes no filters at all.
      const invKey = `${filters.warehouse}|${filters.category}`
      const needInventory = invKey !== inventoryKey
      const needBacklog = !backlogLoaded

      error.value = null
      refreshing.value = true
      try {
        const [summaryData, statsData, inventoryData, backlogData] = await Promise.all([
          api.getDashboardSummary(filters, { signal }),
          api.getDashboardOrderStats(filters, { signal }),
          needInventory ? api.getInventory(filters, { signal }) : null,
          needBacklog ? api.getBacklog({ signal }) : null
        ])
        if (controller !== current) return

        summary.value = summaryData
        stats.value = { ...EMPTY_STATS, ...statsData }
        if (needInventory) {
          inventoryItems.value = inventoryData
          inventoryKey = invKey
        }
        if (needBacklog) {
          allBacklogItems.value = backlogData
          backlogLoaded = true
        }
        loadedFilters.value = requested
        loaded.value = true
      } catch (err) {
        if (isAbortError(err) || controller !== current) return
        console.error('Failed to load dashboard data:', err)
        error.value = describeApiError(err)
      } finally {
        if (controller === current) {
          controller = null
          refreshing.value = false
        }
      }
    }

    // --- Modals --------------------------------------------------------------

    const showProductDetail = (product) => {
      selectedProduct.value = product
      showProductModal.value = true
    }

    const showBacklogDetail = (item) => {
      selectedBacklogItem.value = item
      showBacklogModal.value = true
    }

    const openPOModal = (item) => {
      selectedBacklogForPO.value = item
      poModalMode.value = 'create'
      showPOModal.value = true
    }

    const viewPO = (item) => {
      selectedBacklogForPO.value = item
      poModalMode.value = 'view'
      showPOModal.value = true
    }

    const handlePOCreated = (poData) => {
      // Replace the backlog item immutably so the shallow ref picks it up
      allBacklogItems.value = allBacklogItems.value.map(b => (
        b.id === poData.backlog_item_id
          ? { ...b, purchase_order_id: poData.id, purchase_order: poData }
          : b
      ))
      showPOModal.value = false
    }

    // Watch for filter changes and reload data
    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      loadData()
    })

    onMounted(loadData)
    onBeforeUnmount(() => controller?.abort())

    return {
      t,
      DONUT_CIRCUMFERENCE,
      loaded,
      refreshing,
      error,
      loadData,
      loadedFilters,
      ordersData,
      ordersFulfilledPct,
      fillRate,
      fillRateKpi,
      revenueKpi,
      orderHealthMetrics,
      onTimeClass,
      donutSegments,
      donutAriaLabel,
      categoryRows,
      backlogRows,
      topProductRows,
      selectedCurrency: currentCurrency,
      formatCurrency,
      showProductModal,
      selectedProduct,
      showProductDetail,
      showBacklogModal,
      selectedBacklogItem,
      showBacklogDetail,
      showPOModal,
      selectedBacklogForPO,
      poModalMode,
      openPOModal,
      viewPO,
      handlePOCreated
    }
  }
}
</script>

<style scoped>
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  margin-bottom: 1rem;
}

.refresh-indicator {
  font-size: 0.813rem;
  color: #64748b;
}

.dashboard-content {
  transition: opacity 0.2s ease;
}

/* Dim only when a refresh takes a moment, so fast responses do not flicker */
.dashboard-content.is-refreshing {
  opacity: 0.6;
  transition-delay: 0.15s;
}

.dashboard-error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: 0.5rem;
}

.dashboard-error p {
  margin: 0;
}

.error-title {
  font-weight: 600;
}

.retry-button {
  padding: 0.5rem 1rem;
  border: 1px solid #991b1b;
  border-radius: 6px;
  background: white;
  color: #991b1b;
  font-size: 0.813rem;
  font-weight: 600;
  cursor: pointer;
}

.retry-button:hover {
  background: #fee2e2;
}

.kpi-section {
  margin-bottom: 1.5rem;
}

.section-title {
  font-size: 1rem;
  font-weight: 600;
  color: #475569;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  margin-bottom: 1rem;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(220px, 100%), 1fr));
  gap: 1rem;
}

.kpi-card {
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 1rem;
}

.kpi-header {
  margin-bottom: 0.75rem;
}

.kpi-label {
  font-size: 0.813rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.025em;
}

.kpi-value {
  font-size: 2rem;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 0.5rem;
  letter-spacing: -0.025em;
}

.kpi-goal {
  font-size: 0.813rem;
  color: #64748b;
  margin-bottom: 0.75rem;
}

.kpi-progress-bar {
  width: 100%;
  height: 6px;
  background: #f1f5f9;
  border-radius: 3px;
  overflow: hidden;
}

.kpi-progress {
  height: 100%;
  background: #3b82f6;
  border-radius: 3px;
  transition: width 0.6s ease;
}

.kpi-progress.success {
  background: #10b981;
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
  margin-bottom: 1.5rem;
}

.chart-card.full-width {
  grid-column: 1 / -1;
}

.chart-content {
  padding: 1rem;
}

.legend-dot {
  width: 10px;
  height: 10px;
  border-radius: 2px;
  flex-shrink: 0;
  margin-top: 0.3rem;
}

/* Order Health Dashboard Styles */
.order-health-container {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 1.5rem;
  align-items: center;
  padding: 1rem;
  min-height: 240px;
}

.order-health-chart {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  padding: 0 1rem;
}

.donut-svg-compact {
  width: 200px;
  height: 200px;
  max-width: 100%;
}

.donut-center-label {
  font-size: 12px;
  fill: #64748b;
  font-weight: 500;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.donut-center-value {
  font-size: 36px;
  fill: #0f172a;
  font-weight: 700;
}

.donut-legend-compact {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.625rem 1.25rem;
  list-style: none;
  margin: 0;
  padding: 0;
}

.legend-item-compact {
  display: flex;
  align-items: flex-start;
  gap: 0.5rem;
  font-size: 0.875rem;
  color: #475569;
  font-weight: 500;
}

.legend-text {
  display: flex;
  flex-direction: column;
}

.legend-count {
  font-size: 0.813rem;
  color: #0f172a;
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.order-health-metrics {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  justify-content: center;
  align-items: center;
}

.health-metric {
  display: flex;
  flex-direction: column;
  gap: 0.375rem;
  text-align: center;
  width: 100%;
}

.health-metric-label {
  font-size: 0.688rem;
  color: #64748b;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.health-metric-value {
  font-size: 1.75rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.025em;
}

.metric-good {
  color: #10b981;
}

.metric-warning {
  color: #f59e0b;
}

.metric-bad {
  color: #ef4444;
}

.horizontal-bar-chart {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  padding: 0 1rem;
}

.h-bar-item {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.h-bar-label {
  width: 120px;
  min-width: 120px;
  font-size: 0.875rem;
  font-weight: 600;
  color: #475569;
  flex-shrink: 0;
}

.h-bar-container {
  flex: 1;
  height: 32px;
  background: #f8fafc;
  border-radius: 6px;
  overflow: hidden;
}

.h-bar {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding-right: 0.75rem;
  transition: width 0.6s ease;
}

.h-bar-value {
  font-size: 0.813rem;
  font-weight: 700;
  color: white;
}

.no-data {
  padding: 2rem;
  text-align: center;
  color: #64748b;
  font-size: 0.875rem;
}

.no-backlog {
  padding: 3rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1rem;
}

.success-icon {
  width: 48px;
  height: 48px;
  color: #10b981;
}

.no-backlog-text {
  font-size: 1.125rem;
  color: #047857;
  font-weight: 600;
  margin: 0;
}

.clickable-row {
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.clickable-row:hover {
  background: #eff6ff !important;
}

/* Text-styled button: the keyboard and screen-reader trigger for a row */
.row-link {
  padding: 0;
  border: none;
  background: none;
  font: inherit;
  color: inherit;
  text-align: left;
  cursor: pointer;
  border-radius: 2px;
}

.row-link:hover {
  text-decoration: underline;
}

.delay {
  font-weight: 600;
}

.delay-high {
  color: #dc2626;
}

.delay-medium {
  color: #b45309;
}

.po-button {
  padding: 0.5rem 1rem;
  border: none;
  border-radius: 6px;
  font-size: 0.813rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
}

.po-button.create {
  background: #3b82f6;
  color: white;
}

.po-button.create:hover {
  background: #2563eb;
  transform: translateY(-1px);
  box-shadow: 0 2px 4px rgba(59, 130, 246, 0.3);
}

.po-button.view {
  background: #64748b;
  color: white;
}

.po-button.view:hover {
  background: #475569;
  transform: translateY(-1px);
  box-shadow: 0 2px 4px rgba(100, 116, 139, 0.3);
}

@media (max-width: 1024px) {
  .charts-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .order-health-container {
    grid-template-columns: minmax(0, 1fr);
  }

  .h-bar-label {
    width: 96px;
    min-width: 96px;
  }
}
</style>

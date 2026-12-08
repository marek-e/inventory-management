<template>
  <div class="dashboard">
    <span class="sr-only" role="status">{{ refreshing && loaded ? t('dashboard.updating') : '' }}</span>

    <div v-if="error" class="error dashboard-error" role="alert">
      <p class="error-title">{{ t('dashboard.loadError') }}</p>
      <p class="error-detail">{{ t(error.key, error.params) }}</p>
      <button type="button" class="btn btn-secondary btn-compact" @click="loadData">{{ t('common.retry') }}</button>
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
        <div class="stats-grid kpi-grid">
          <div class="stat-card kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.inventoryTurnover') }}</span>
            </div>
            <div class="kpi-value">4.2</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 4.5 (-6.67%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" style="width: 93.33%"></div>
            </div>
          </div>

          <div class="stat-card kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.ordersFulfilled') }}</span>
            </div>
            <div class="kpi-value">{{ ordersData.fulfilled }}</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: {{ ordersData.goal }} ({{ ordersFulfilledPct }}%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" :style="{ width: ordersFulfilledPct + '%' }"></div>
            </div>
          </div>

          <div class="stat-card kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.orderFillRate') }}</span>
            </div>
            <div class="kpi-value">{{ fillRate }}%</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 95% ({{ fillRateKpi.deltaText }}%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress is-success" :style="{ width: fillRateKpi.widthPct + '%' }"></div>
            </div>
          </div>

          <div class="stat-card kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{
                t(loadedFilters.period === 'all' ? 'dashboard.kpi.revenueYTD' : 'dashboard.kpi.revenueMTD')
              }}</span>
            </div>
            <div class="kpi-value">{{ revenueKpi.valueText }}</div>
            <div class="kpi-goal">
              {{ t('dashboard.kpi.goal') }}: {{ revenueKpi.goalText }} ({{ revenueKpi.deltaText }}%)
            </div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress" :style="{ width: revenueKpi.widthPct + '%' }"></div>
            </div>
          </div>

          <div class="stat-card kpi-card">
            <div class="kpi-header">
              <span class="kpi-label">{{ t('dashboard.kpi.avgProcessingTime') }}</span>
            </div>
            <div class="kpi-value">2.8</div>
            <div class="kpi-goal">{{ t('dashboard.kpi.goal') }}: 3.0 (-6.67%)</div>
            <div class="kpi-progress-bar">
              <div class="kpi-progress is-success" style="width: 93.33%"></div>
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
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.orderHealth.title') }}</h3>
          </div>
          <div class="chart-content">
            <div class="order-health-container">
              <!-- Left: Donut Chart -->
              <div class="order-health-chart">
                <svg viewBox="0 0 200 200" class="donut-svg-compact" role="img" :aria-label="donutAriaLabel">
                  <circle cx="100" cy="100" r="65" fill="none" class="donut-track" stroke-width="25" />
                  <circle
                    v-for="seg in donutSegments"
                    :key="seg.key"
                    cx="100"
                    cy="100"
                    r="65"
                    fill="none"
                    :style="{ stroke: seg.color }"
                    stroke-width="25"
                    :stroke-dasharray="`${seg.length} ${DONUT_CIRCUMFERENCE}`"
                    :stroke-dashoffset="-seg.offset"
                    transform="rotate(-90 100 100)"
                  />
                  <text x="100" y="90" text-anchor="middle" class="donut-center-label">
                    {{ t('dashboard.orderHealth.total') }}
                  </text>
                  <text x="100" y="120" text-anchor="middle" class="donut-center-value">
                    {{ orderHealthMetrics.totalOrders }}
                  </text>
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
                  <div class="health-metric-value">
                    {{ formatCurrency(orderHealthMetrics.totalValue, selectedCurrency) }}
                  </div>
                </div>
                <div class="health-metric">
                  <div class="health-metric-label">{{ t('dashboard.orderHealth.avgOrderValue') }}</div>
                  <div class="health-metric-value">
                    {{ formatCurrency(orderHealthMetrics.avgOrderValue, selectedCurrency) }}
                  </div>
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
        <div class="card">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.inventoryValue.title') }}</h3>
          </div>
          <div class="chart-content">
            <div class="horizontal-bar-chart" v-if="categoryRows.length > 0">
              <div v-for="cat in categoryRows" :key="cat.category" class="h-bar-item">
                <div class="h-bar-label">{{ cat.label }}</div>
                <div class="h-bar-container">
                  <div class="h-bar" :style="{ width: cat.widthPct + '%', background: cat.color }"></div>
                </div>
                <div class="h-bar-value">{{ cat.valueText }}</div>
              </div>
            </div>
            <div v-else class="no-data">{{ t('dashboard.inventoryShortages.noData') }}</div>
          </div>
        </div>

        <!-- Inventory Shortages -->
        <div class="card full-width">
          <div class="card-header">
            <h3 class="card-title">{{ t('dashboard.inventoryShortages.title') }} ({{ backlogRows.length }})</h3>
          </div>
          <div v-if="backlogRows.length === 0" class="no-backlog">
            <CircleCheck class="success-icon" aria-hidden="true" />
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
                  <td>
                    <strong>{{ row.item.item_sku }}</strong>
                  </td>
                  <td class="wrap">{{ row.itemName }}</td>
                  <td>{{ row.item.quantity_needed }}</td>
                  <td>{{ row.item.quantity_available }}</td>
                  <td>
                    <span class="badge danger">
                      {{ row.shortage }} {{ t('dashboard.inventoryShortages.unitsShort') }}
                    </span>
                  </td>
                  <td>
                    <span :class="['days-delayed', row.delayClass]">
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
                      class="btn btn-primary btn-compact"
                      :aria-label="row.poLabel"
                      @click="openPOModal(row.item)"
                    >
                      {{ t('dashboard.inventoryShortages.createPO') }}
                    </button>
                    <button
                      v-else
                      type="button"
                      class="btn btn-secondary btn-compact"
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
        <div class="card full-width">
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
                  <td>
                    <strong>{{ row.revenueText }}</strong>
                  </td>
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

    <ProductDetailModal :is-open="showProductModal" :product="selectedProduct" @close="showProductModal = false" />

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
import { CircleCheck } from '@lucide/vue'
import ProductDetailModal from '../components/ProductDetailModal.vue'
import BacklogDetailModal from '../components/BacklogDetailModal.vue'
import PurchaseOrderModal from '../components/PurchaseOrderModal.vue'

// 2 * PI * r for the r=65 donut ring
const DONUT_CIRCUMFERENCE = 2 * Math.PI * 65

const STATUS_SEGMENTS = [
  { key: 'delivered', color: 'var(--color-success)' },
  { key: 'shipped', color: 'var(--color-info)' },
  { key: 'processing', color: 'var(--color-warning)' },
  { key: 'backordered', color: 'var(--color-danger)' },
]

const CATEGORY_KEYS = {
  'Circuit Boards': 'categories.circuitBoards',
  Sensors: 'categories.sensors',
  Actuators: 'categories.actuators',
  Controllers: 'categories.controllers',
  'Power Supplies': 'categories.powerSupplies',
}

const PRIORITY_KEYS = { high: 'priority.high', medium: 'priority.medium', low: 'priority.low' }

const STOCK_LEVELS = {
  'In Stock': { key: 'status.inStock', badge: 'success' },
  'Low Stock': { key: 'status.lowStock', badge: 'warning' },
  Unknown: { key: 'dashboard.topProducts.unknown', badge: 'danger' },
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
  products: [],
}

export default {
  name: 'Dashboard',
  components: {
    CircleCheck,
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
    const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } = useFilters()

    // Filters the on-screen data was loaded with. Derived values use these,
    // not the live selections, so content stays consistent while refreshing.
    const loadedFilters = shallowRef({ period: 'all', warehouse: 'all', category: 'all' })

    const ordersData = { fulfilled: 187, goal: 200 }
    const fillRate = 96.8

    const ordersFulfilledPct = ((ordersData.fulfilled / ordersData.goal) * 100).toFixed(2)

    const fillRateKpi = {
      deltaText: `${fillRate - 95 > 0 ? '+' : ''}${(fillRate - 95).toFixed(2)}`,
      widthPct: (fillRate / 95) * 100,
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
        widthPct: Math.min((value / goal) * 100, 100),
      }
    })

    const statusData = computed(() => ({ ...EMPTY_STATS.status_counts, ...stats.value.status_counts }))

    const orderHealthMetrics = computed(() => ({
      totalOrders: stats.value.total_orders || 0,
      totalValue: stats.value.total_value || 0,
      avgOrderValue: stats.value.avg_order_value || 0,
      onTimeRate: stats.value.on_time_rate || 0,
      avgFulfillmentDays: stats.value.avg_fulfillment_days || 0,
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
      return STATUS_SEGMENTS.map((s) => {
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
          offset,
        }
        offset += length
        return segment
      })
    })

    const donutAriaLabel = computed(() =>
      t('dashboard.orderHealth.chartLabel', {
        total: orderHealthMetrics.value.totalOrders,
        parts: donutSegments.value
          .map((s) => `${s.label} ${s.count} (${s.percentText}%)`)
          .join(t('dashboard.listSeparator')),
      })
    )

    const categoryLabel = (category) => (CATEGORY_KEYS[category] ? t(CATEGORY_KEYS[category]) : category)

    const categoryRows = computed(() => {
      // Only include inventory items that have orders in the selected period.
      // With no period selected (all), include every inventory item.
      const orderedSkus = new Set(stats.value.ordered_skus || [])
      const itemsToInclude =
        loadedFilters.value.period === 'all'
          ? inventoryItems.value
          : inventoryItems.value.filter((item) => orderedSkus.has(item.sku))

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
      const max = rows.length ? Math.max(...rows.map((c) => c.value)) : 1
      const currency = currentCurrency.value
      return rows.map((c) => ({
        ...c,
        label: categoryLabel(c.name),
        color: 'var(--chart-1)', // single color for all categories
        widthPct: (c.value / max) * 100,
        valueText: currency === 'JPY' ? formatCurrency(c.value, currency) : formatCurrencyCompact(c.value, currency),
      }))
    })

    const inventoryBySku = computed(() => new Map(inventoryItems.value.map((i) => [i.sku, i])))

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
          stockLevel: invItem
            ? invItem.quantity_on_hand > invItem.reorder_point
              ? 'In Stock'
              : 'Low Stock'
            : 'Unknown',
          quantityOnHand: invItem?.quantity_on_hand,
          reorderPoint: invItem?.reorder_point,
          firstOrderDate: p.first_order_date,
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
      return topProducts.value.map((product) => {
        const name = translateProductName(product.name)
        const stock = STOCK_LEVELS[product.stockLevel] || STOCK_LEVELS.Unknown
        return {
          product,
          name,
          detailsLabel: t('dashboard.topProducts.viewDetails', { name }),
          categoryLabel:
            product.category === 'Unknown' ? t('dashboard.topProducts.unknown') : categoryLabel(product.category),
          revenueText: formatCurrency(product.revenue, currency),
          firstOrderText: formatDate(product.firstOrderDate, locale, DATE_SHORT, '-'),
          stockBadge: stock.badge,
          stockLabel: t(stock.key),
        }
      })
    })

    // Backlog is filter-independent on the server; narrow it to the SKUs in the
    // warehouse/category-filtered inventory.
    const backlogItems = computed(() => {
      const { warehouse, category } = loadedFilters.value
      if (warehouse === 'all' && category === 'all') return allBacklogItems.value
      const validSkus = inventoryBySku.value
      return allBacklogItems.value.filter((b) => validSkus.has(b.item_sku))
    })

    const backlogRows = computed(() =>
      backlogItems.value.map((item) => {
        const priorityKey = PRIORITY_KEYS[String(item.priority).toLowerCase()]
        return {
          item,
          itemName: translateProductName(item.item_name),
          shortage: Math.abs(item.quantity_needed - item.quantity_available),
          delayClass: item.days_delayed > 7 ? 'delay-high' : 'delay-medium',
          priorityLabel: priorityKey ? t(priorityKey) : item.priority,
          detailsLabel: t('dashboard.inventoryShortages.viewDetails', { id: item.order_id }),
          poLabel: t(
            item.purchase_order_id
              ? 'dashboard.inventoryShortages.viewPOFor'
              : 'dashboard.inventoryShortages.createPOFor',
            { id: item.order_id }
          ),
        }
      })
    )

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
        category: filters.category,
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
          needBacklog ? api.getBacklog({ signal }) : null,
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
      allBacklogItems.value = allBacklogItems.value.map((b) =>
        b.id === poData.backlog_item_id ? { ...b, purchase_order_id: poData.id, purchase_order: poData } : b
      )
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
      handlePOCreated,
    }
  },
}
</script>

<style scoped>
.dashboard {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
}

.dashboard-content {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
  transition: opacity var(--duration) var(--ease);
}

/* Dim only when a refresh takes a moment, so fast responses do not flicker */
.dashboard-content.is-refreshing {
  opacity: 0.6;
  transition-delay: var(--duration-fast);
}

.dashboard-error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--space-2);
}

.dashboard-error p {
  margin: 0;
}

.error-title {
  font-weight: var(--weight-semibold);
}

.section-title {
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
  margin-bottom: var(--space-3);
}

.summary-section .section-title {
  margin-bottom: 0;
}

/* KPI cards */
.kpi-grid {
  margin-bottom: 0;
}

.kpi-header {
  margin-bottom: var(--space-3);
}

.kpi-label {
  font-size: var(--text-xs);
  font-weight: var(--weight-semibold);
  color: var(--color-text-muted);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.kpi-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  margin-bottom: var(--space-2);
  letter-spacing: var(--tracking-tight);
  line-height: var(--leading-tight);
  font-variant-numeric: tabular-nums;
}

.kpi-goal {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
  margin-bottom: var(--space-3);
}

.kpi-progress-bar {
  width: 100%;
  height: var(--progress-height);
  background: var(--color-surface-subtle);
  border-radius: var(--radius-full);
  overflow: hidden;
}

.kpi-progress {
  height: 100%;
  background: var(--color-info);
  border-radius: var(--radius-full);
  transition: width var(--duration) var(--ease);
}

.kpi-progress.is-success {
  background: var(--color-success);
}

/* Cards grid */
.charts-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-6);
}

.charts-grid .card {
  margin-bottom: 0;
  min-width: 0;
}

.charts-grid .full-width {
  grid-column: 1 / -1;
}

/* Order health */
.order-health-container {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(var(--grid-min-stat), 1fr));
  gap: var(--space-6);
  align-items: center;
}

.order-health-chart {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: var(--space-4);
}

.donut-svg-compact {
  width: var(--chart-donut-size);
  height: var(--chart-donut-size);
}

.donut-track {
  fill: none;
  stroke: var(--chart-grid);
}

.donut-center-label {
  font-size: var(--text-xs);
  fill: var(--chart-axis);
  font-weight: var(--weight-medium);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.donut-center-value {
  font-size: var(--text-2xl);
  fill: var(--color-text);
  font-weight: var(--weight-bold);
}

.donut-legend-compact {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--space-2) var(--space-5);
  list-style: none;
  margin: 0;
  padding: 0;
}

.legend-item-compact {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  font-size: var(--text-base);
  color: var(--color-text-muted);
  font-weight: var(--weight-medium);
}

.legend-dot {
  width: var(--legend-dot-size);
  height: var(--legend-dot-size);
  border-radius: var(--radius-full);
  flex-shrink: 0;
}

.legend-text {
  display: flex;
  flex-direction: column;
}

.legend-count {
  font-size: var(--text-sm);
  color: var(--color-text);
  font-weight: var(--weight-semibold);
  font-variant-numeric: tabular-nums;
}

.order-health-metrics {
  display: flex;
  flex-direction: column;
  gap: var(--space-5);
  justify-content: center;
  align-items: center;
}

.health-metric {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  text-align: center;
  width: 100%;
}

.health-metric-label {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  font-weight: var(--weight-semibold);
  text-transform: uppercase;
  letter-spacing: var(--tracking-wide);
}

.health-metric-value {
  font-size: var(--text-xl);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  letter-spacing: var(--tracking-tight);
  font-variant-numeric: tabular-nums;
}

.metric-good {
  color: var(--color-success-text);
}

.metric-warning {
  color: var(--color-warning-text);
}

.metric-bad {
  color: var(--color-danger-text);
}

/* Inventory value bars */
.horizontal-bar-chart {
  display: flex;
  flex-direction: column;
  gap: var(--space-4);
}

.h-bar-item {
  display: grid;
  grid-template-columns: var(--chart-bar-label-width) minmax(0, 1fr) auto;
  align-items: center;
  gap: var(--space-3);
}

.h-bar-label {
  font-size: var(--text-base);
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
  overflow-wrap: anywhere;
}

.h-bar-container {
  height: var(--chart-bar-height);
  background: var(--color-surface-subtle);
  border-radius: var(--radius-sm);
  overflow: hidden;
}

.h-bar {
  height: 100%;
  transition: width var(--duration) var(--ease);
}

.h-bar-value {
  font-size: var(--text-sm);
  font-weight: var(--weight-semibold);
  color: var(--color-text);
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.no-data {
  padding: var(--space-12) var(--space-4);
  text-align: center;
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.no-backlog {
  padding: var(--space-12) var(--space-4);
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--space-4);
}

.success-icon {
  width: var(--icon-tile);
  height: var(--icon-tile);
  color: var(--color-success);
}

.no-backlog-text {
  font-size: var(--text-md);
  color: var(--color-success-text);
  font-weight: var(--weight-semibold);
  margin: 0;
}

/* Tables scroll inside their card; headers and names wrap, codes and badges don't */
.table-container td {
  white-space: nowrap;
}

.table-container td.wrap {
  white-space: normal;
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
  border-radius: var(--radius-sm);
}

.row-link:hover {
  text-decoration: underline;
}

.row-link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.days-delayed {
  font-weight: var(--weight-semibold);
}

.days-delayed.delay-high {
  color: var(--color-danger-text);
}

.days-delayed.delay-medium {
  color: var(--color-warning-text);
}

.btn-compact {
  height: var(--control-height-sm);
  padding: 0 var(--space-3);
  white-space: nowrap;
}

@media (max-width: 1024px) {
  .charts-grid {
    grid-template-columns: minmax(0, 1fr);
  }
}

@media (max-width: 640px) {
  .h-bar-item {
    grid-template-columns: minmax(0, 1fr) auto;
  }

  .h-bar-container {
    grid-column: 1 / -1;
    grid-row: 2;
  }

  .donut-legend-compact {
    grid-template-columns: minmax(0, 1fr);
  }
}
</style>

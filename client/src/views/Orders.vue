<template>
  <div class="orders">
    <div class="page-header">
      <h2>{{ t('orders.title') }}</h2>
      <p>{{ t('orders.description') }}</p>
    </div>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <!-- Submitted restock orders don't depend on the filters; loaded once -->
    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('orders.submittedOrders.title') }} ({{ restockOrders.length }})</h3>
      </div>
      <div v-if="restockError" class="error error-block" role="alert">
        <span>{{ t('orders.submittedOrders.loadError') }} {{ t(restockError.key, restockError.params) }}</span>
        <button type="button" class="retry-button" @click="loadRestockOrders">{{ t('common.retry') }}</button>
      </div>
      <div v-else-if="!restockLoaded" class="loading" role="status">{{ t('common.loading') }}</div>
      <div v-else class="table-container">
        <table class="orders-table">
          <thead>
            <tr>
              <th class="col-order-number">{{ t('orders.submittedOrders.orderNumber') }}</th>
              <th class="col-items">{{ t('orders.submittedOrders.items') }}</th>
              <th class="col-date">{{ t('orders.submittedOrders.submittedDate') }}</th>
              <th class="col-lead">{{ t('orders.submittedOrders.leadTime') }}</th>
              <th class="col-date">{{ t('orders.submittedOrders.expectedDelivery') }}</th>
              <th class="col-value">{{ t('orders.submittedOrders.totalCost') }}</th>
              <th class="col-status">{{ t('orders.submittedOrders.status') }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-if="restockOrders.length === 0">
              <td colspan="7" class="empty-cell">{{ t('orders.submittedOrders.empty') }}</td>
            </tr>
            <tr v-for="order in restockOrders" :key="order.id">
              <td class="col-order-number"><strong>{{ order.order_number }}</strong></td>
              <td class="col-items">
                <details class="items-details" @toggle="onItemsToggle(`r-${order.id}`, $event)">
                  <summary class="items-summary">
                    {{ t('orders.itemsCount', { count: order.items.length }) }}
                  </summary>
                  <div v-if="openItemIds.has(`r-${order.id}`)" class="items-dropdown">
                    <div v-for="item in order.items" :key="item.sku" class="item-entry">
                      <span class="item-name">{{ translateProductName(item.name) }}</span>
                      <span class="item-meta">{{ item.quantity }} &times; {{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</span>
                    </div>
                  </div>
                </details>
              </td>
              <td class="col-date">{{ fmtDate(order.submitted_date) }}</td>
              <td class="col-lead">{{ t('orders.submittedOrders.leadTimeDays', { days: order.lead_time_days }) }}</td>
              <td class="col-date">{{ fmtDate(order.expected_delivery) }}</td>
              <td class="col-value"><strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong></td>
              <td class="col-status"><span class="badge info">{{ t('orders.submittedOrders.statusSubmitted') }}</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="retry-button" @click="loadOrders">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else class="view-content" :class="{ refreshing: loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="stats-grid">
        <div v-for="card in statusCards" :key="card.status" :class="['stat-card', card.variant]">
          <div class="stat-label">{{ t(`status.${card.status}`) }}</div>
          <div class="stat-value">{{ statusCounts[card.status] ?? 0 }}</div>
        </div>
      </div>

      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('orders.allOrders') }} ({{ totalOrders }})</h3>
        </div>
        <div class="table-container">
          <table class="orders-table">
            <thead>
              <tr>
                <th class="col-order-number">{{ t('orders.table.orderNumber') }}</th>
                <th class="col-customer">{{ t('orders.table.customer') }}</th>
                <th class="col-items">{{ t('orders.table.items') }}</th>
                <th class="col-status">{{ t('orders.table.status') }}</th>
                <th class="col-date">{{ t('orders.table.orderDate') }}</th>
                <th class="col-date">{{ t('orders.table.expectedDelivery') }}</th>
                <th class="col-value">{{ t('orders.table.totalValue') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="orders.length === 0">
                <td colspan="7" class="empty-cell">{{ t('orders.empty') }}</td>
              </tr>
              <tr v-for="order in orders" :key="order.id">
                <td class="col-order-number"><strong>{{ order.order_number }}</strong></td>
                <td class="col-customer">{{ translateCustomerName(order.customer) }}</td>
                <td class="col-items">
                  <details class="items-details" @toggle="onItemsToggle(`o-${order.id}`, $event)">
                    <summary class="items-summary">
                      {{ t('orders.itemsCount', { count: order.items.length }) }}
                    </summary>
                    <!-- Line items are only rendered while the disclosure is open -->
                    <div v-if="openItemIds.has(`o-${order.id}`)" class="items-dropdown">
                      <!-- Static list that never reorders; an order can repeat a SKU, so the position disambiguates -->
                      <div v-for="(item, idx) in order.items" :key="`${item.sku}-${idx}`" class="item-entry">
                        <span class="item-name">{{ translateProductName(item.name) }}</span>
                        <span class="item-meta">{{ t('orders.quantity') }}: {{ item.quantity }} &times; {{ formatCurrencyWithDecimals(item.unit_price, currentCurrency, 2) }}</span>
                      </div>
                    </div>
                  </details>
                </td>
                <td class="col-status">
                  <span :class="['badge', statusClass[order.status] || 'info']">
                    {{ t(`status.${order.status.toLowerCase()}`) }}
                  </span>
                </td>
                <td class="col-date">{{ fmtDate(order.order_date) }}</td>
                <td class="col-date">{{ fmtDate(order.expected_delivery) }}</td>
                <td class="col-value"><strong>{{ formatCurrencyWithDecimals(order.total_value, currentCurrency, 2) }}</strong></td>
              </tr>
            </tbody>
          </table>
        </div>
        <nav v-if="totalOrders > 0" class="pagination" :aria-label="t('orders.pagination')">
          <span class="pagination-range">{{ t('common.showingRange', pageRange) }}</span>
          <div class="pagination-controls">
            <button
              type="button"
              class="pagination-button"
              :aria-disabled="page <= 1 ? 'true' : 'false'"
              @click="goToPage(page - 1)"
            >
              {{ t('common.previous') }}
            </button>
            <span class="pagination-page" aria-live="polite">{{ t('common.pageOf', { page, total: totalPages }) }}</span>
            <button
              type="button"
              class="pagination-button"
              :aria-disabled="page >= totalPages ? 'true' : 'false'"
              @click="goToPage(page + 1)"
            >
              {{ t('common.next') }}
            </button>
          </div>
        </nav>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, shallowRef, computed, watch, onMounted, onBeforeUnmount } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'
import { formatDate, DATE_SHORT } from '../utils/date'

const PAGE_SIZE = 50

const STATUS_CARDS = [
  { status: 'delivered', variant: 'success' },
  { status: 'shipped', variant: 'info' },
  { status: 'processing', variant: 'warning' },
  { status: 'backordered', variant: 'danger' }
]

const STATUS_CLASS = {
  Delivered: 'success',
  Shipped: 'info',
  Processing: 'warning',
  Backordered: 'danger'
}

export default {
  name: 'Orders',
  setup() {
    const { t, currentLocale, currentCurrency, translateProductName, translateCustomerName } = useI18n()

    const loaded = ref(false)
    const loading = ref(false)
    const error = ref(null)
    const orders = shallowRef([])
    const totalOrders = ref(0)
    const page = ref(1)
    const statusCounts = shallowRef({})

    const restockOrders = shallowRef([])
    const restockLoaded = ref(false)
    const restockError = ref(null)

    // Ids of the item disclosures that are open; line items render only for these
    const openItemIds = shallowRef(new Set())

    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      getCurrentFilters
    } = useFilters()

    const notAvailable = computed(() => t('common.notAvailable'))
    const fmtDate = (value) => formatDate(value, currentLocale.value, DATE_SHORT, notAvailable.value)

    const totalPages = computed(() => Math.max(1, Math.ceil(totalOrders.value / PAGE_SIZE)))
    const pageRange = computed(() => {
      const from = totalOrders.value === 0 ? 0 : (page.value - 1) * PAGE_SIZE + 1
      return { from, to: (page.value - 1) * PAGE_SIZE + orders.value.length, total: totalOrders.value }
    })

    // Only the newest orders request may update the view; older ones are aborted
    let ordersController = null
    // Status counts depend on the filters only, so a page change doesn't refetch them
    let statsStale = true

    const loadOrders = async () => {
      ordersController?.abort()
      const controller = new AbortController()
      ordersController = controller
      const { signal } = controller
      const withStats = statsStale

      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const [pageResult, stats] = await Promise.all([
          api.getOrdersPage(filters, { limit: PAGE_SIZE, offset: (page.value - 1) * PAGE_SIZE, signal }),
          withStats ? api.getDashboardOrderStats(filters, { signal }) : null
        ])
        if (signal.aborted) return
        orders.value = pageResult.items
        totalOrders.value = pageResult.total
        if (stats) {
          statusCounts.value = stats.status_counts || {}
          statsStale = false
        }
        openItemIds.value = new Set()
        loaded.value = true
      } catch (err) {
        if (isAbortError(err) || signal.aborted) return
        console.error('Failed to load orders:', err)
        error.value = describeApiError(err)
      } finally {
        if (ordersController === controller) {
          loading.value = false
          ordersController = null
        }
      }
    }

    let restockController = null

    const loadRestockOrders = async () => {
      restockController?.abort()
      const controller = new AbortController()
      restockController = controller
      restockError.value = null
      try {
        const result = await api.getRestockOrders({ signal: controller.signal })
        if (controller.signal.aborted) return
        restockOrders.value = result
        restockLoaded.value = true
      } catch (err) {
        if (isAbortError(err) || controller.signal.aborted) return
        console.error('Failed to load submitted orders:', err)
        restockError.value = describeApiError(err)
      }
    }

    const goToPage = (target) => {
      if (target < 1 || target > totalPages.value || target === page.value) return
      page.value = target
      loadOrders()
    }

    const onItemsToggle = (id, event) => {
      const next = new Set(openItemIds.value)
      if (event.target.open) next.add(id)
      else next.delete(id)
      openItemIds.value = next
    }

    watch([selectedPeriod, selectedLocation, selectedCategory, selectedStatus], () => {
      page.value = 1
      statsStale = true
      loadOrders()
    })

    onMounted(() => {
      loadOrders()
      loadRestockOrders()
    })

    onBeforeUnmount(() => {
      ordersController?.abort()
      restockController?.abort()
    })

    return {
      t,
      loaded,
      loading,
      error,
      orders,
      totalOrders,
      page,
      totalPages,
      pageRange,
      statusCounts,
      statusCards: STATUS_CARDS,
      statusClass: STATUS_CLASS,
      restockOrders,
      restockLoaded,
      restockError,
      openItemIds,
      currentCurrency,
      formatCurrencyWithDecimals,
      fmtDate,
      loadOrders,
      loadRestockOrders,
      goToPage,
      onItemsToggle,
      translateProductName,
      translateCustomerName
    }
  }
}
</script>

<style scoped>
.orders {
  position: relative;
}

.view-content {
  position: relative;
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

.card > .error-block {
  margin: 1rem 1.5rem;
}

.retry-button,
.pagination-button {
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

.retry-button:hover,
.pagination-button:hover:not([aria-disabled='true']) {
  background: #f1f5f9;
}

.pagination-button[aria-disabled='true'] {
  color: #64748b;
  background: #f8fafc;
  cursor: not-allowed;
}

/* Focus ring comes from the global :focus-visible rule in App.vue */
.items-summary {
  border-radius: 4px;
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.75rem 1.5rem;
  border-top: 1px solid #e2e8f0;
}

.pagination-range,
.pagination-page {
  font-size: 0.875rem;
  color: #64748b;
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.empty-cell {
  text-align: center;
  color: #64748b;
  padding: 2rem;
}

/* Fixed table layout to prevent column shifting */
.orders-table {
  table-layout: fixed;
  width: 100%;
  min-width: 980px;
}

/* Column widths */
.col-order-number {
  width: 130px;
}

.col-customer {
  width: 180px;
}

.col-items {
  width: 200px;
}

.col-status {
  width: 130px;
}

.col-date {
  width: 140px;
}

.col-value {
  width: 120px;
}

.col-lead {
  width: 110px;
}

/* Items details styling */
.items-details {
  position: relative;
}

.items-summary {
  cursor: pointer;
  color: #2563eb;
  font-weight: 500;
  list-style: none;
  user-select: none;
  display: inline-block;
}

.items-summary::-webkit-details-marker {
  display: none;
}

.items-summary::before {
  content: '▶';
  display: inline-block;
  margin-right: 0.375rem;
  font-size: 0.75rem;
  transition: transform 0.2s;
}

.items-details[open] .items-summary::before {
  transform: rotate(90deg);
}

.items-summary:hover {
  color: #1d4ed8;
  text-decoration: underline;
}

/* Dropdown container */
.items-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  margin-top: 0.5rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  padding: 0.75rem;
  z-index: 10;
  min-width: 300px;
  max-width: 400px;
}

.item-entry {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
  padding: 0.5rem;
  border-bottom: 1px solid #f1f5f9;
}

.item-entry:last-child {
  border-bottom: none;
}

.item-name {
  font-size: 0.875rem;
  font-weight: 500;
  color: #0f172a;
}

.item-meta {
  font-size: 0.813rem;
  color: #64748b;
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .items-summary::before {
    transition: none;
  }
}
</style>

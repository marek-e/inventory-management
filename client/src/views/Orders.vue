<template>
  <div class="orders">
    <p class="page-subtitle">{{ t('orders.description') }}</p>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <!-- Submitted restock orders don't depend on the filters; loaded once -->
    <div class="card">
      <div class="card-header">
        <h3 class="card-title">{{ t('orders.submittedOrders.title') }} ({{ restockOrders.length }})</h3>
      </div>
      <div v-if="restockError" class="error error-block" role="alert">
        <span>{{ t('orders.submittedOrders.loadError') }} {{ t(restockError.key, restockError.params) }}</span>
        <button type="button" class="btn btn-secondary" @click="loadRestockOrders">{{ t('common.retry') }}</button>
      </div>
      <div v-else-if="!restockLoaded" class="loading" role="status">{{ t('common.loading') }}</div>
      <div v-else class="table-container">
        <table>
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
              <td class="col-order-number nowrap">
                <strong>{{ order.order_number }}</strong>
              </td>
              <td class="col-items">
                <details class="items-details" @toggle="onItemsToggle(`r-${order.id}`, $event)">
                  <summary class="items-summary">
                    <ChevronRight class="icon chevron" aria-hidden="true" />
                    {{ t('orders.itemsCount', { count: order.items.length }) }}
                  </summary>
                  <div v-if="openItemIds.has(`r-${order.id}`)" class="items-dropdown">
                    <div v-for="item in order.items" :key="item.sku" class="item-entry">
                      <span class="item-name">{{ translateProductName(item.name) }}</span>
                      <span class="item-meta"
                        >{{ item.quantity }} &times;
                        {{ formatCurrencyWithDecimals(item.unit_cost, currentCurrency, 2) }}</span
                      >
                    </div>
                  </div>
                </details>
              </td>
              <td class="col-date nowrap">{{ fmtDate(order.submitted_date) }}</td>
              <td class="col-lead nowrap">
                {{ t('orders.submittedOrders.leadTimeDays', { days: order.lead_time_days }) }}
              </td>
              <td class="col-date nowrap">{{ fmtDate(order.expected_delivery) }}</td>
              <td class="col-value nowrap">
                <strong>{{ formatCurrencyWithDecimals(order.total_cost, currentCurrency, 2) }}</strong>
              </td>
              <td class="col-status nowrap">
                <span class="badge info">{{ t('orders.submittedOrders.statusSubmitted') }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="btn btn-secondary" @click="loadOrders">{{ t('common.retry') }}</button>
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
          <table>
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
                <td class="col-order-number nowrap">
                  <strong>{{ order.order_number }}</strong>
                </td>
                <td class="col-customer">{{ translateCustomerName(order.customer) }}</td>
                <td class="col-items">
                  <details class="items-details" @toggle="onItemsToggle(`o-${order.id}`, $event)">
                    <summary class="items-summary">
                      <ChevronRight class="icon chevron" aria-hidden="true" />
                      {{ t('orders.itemsCount', { count: order.items.length }) }}
                    </summary>
                    <!-- Line items are only rendered while the disclosure is open -->
                    <div v-if="openItemIds.has(`o-${order.id}`)" class="items-dropdown">
                      <!-- Static list that never reorders; an order can repeat a SKU, so the position disambiguates -->
                      <div v-for="(item, idx) in order.items" :key="`${item.sku}-${idx}`" class="item-entry">
                        <span class="item-name">{{ translateProductName(item.name) }}</span>
                        <span class="item-meta"
                          >{{ t('orders.quantity') }}: {{ item.quantity }} &times;
                          {{ formatCurrencyWithDecimals(item.unit_price, currentCurrency, 2) }}</span
                        >
                      </div>
                    </div>
                  </details>
                </td>
                <td class="col-status nowrap">
                  <span :class="['badge', statusClass[order.status] || 'info']">
                    {{ t(`status.${order.status.toLowerCase()}`) }}
                  </span>
                </td>
                <td class="col-date nowrap">{{ fmtDate(order.order_date) }}</td>
                <td class="col-date nowrap">{{ fmtDate(order.expected_delivery) }}</td>
                <td class="col-value nowrap">
                  <strong>{{ formatCurrencyWithDecimals(order.total_value, currentCurrency, 2) }}</strong>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
        <nav v-if="totalOrders > 0" class="pagination" :aria-label="t('orders.pagination')">
          <span class="pagination-range">{{ t('common.showingRange', pageRange) }}</span>
          <div class="pagination-controls">
            <button
              type="button"
              class="btn btn-secondary"
              :aria-disabled="page <= 1 ? 'true' : 'false'"
              @click="goToPage(page - 1)"
            >
              {{ t('common.previous') }}
            </button>
            <span class="pagination-page" aria-live="polite">{{
              t('common.pageOf', { page, total: totalPages })
            }}</span>
            <button
              type="button"
              class="btn btn-secondary"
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
import { ChevronRight } from '@lucide/vue'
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
  { status: 'backordered', variant: 'danger' },
]

const STATUS_CLASS = {
  Delivered: 'success',
  Shipped: 'info',
  Processing: 'warning',
  Backordered: 'danger',
}

export default {
  name: 'Orders',
  components: { ChevronRight },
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

    const { selectedPeriod, selectedLocation, selectedCategory, selectedStatus, getCurrentFilters } = useFilters()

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
          withStats ? api.getDashboardOrderStats(filters, { signal }) : null,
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
      translateCustomerName,
    }
  },
}
</script>

<style scoped>
.orders {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
}

.page-subtitle {
  color: var(--color-text-muted);
  font-size: var(--text-base);
}

.view-content {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-6);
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

.card > .error-block {
  margin: 0;
}

.btn[aria-disabled='true'] {
  color: var(--color-text-subtle);
  background: var(--color-surface-subtle);
  cursor: not-allowed;
}

.btn[aria-disabled='true']:hover {
  background: var(--color-surface-subtle);
}

.pagination {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: var(--space-3);
  margin-top: var(--space-4);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}

.pagination-range,
.pagination-page {
  font-size: var(--text-sm);
  color: var(--color-text-muted);
}

.pagination-controls {
  display: flex;
  align-items: center;
  gap: var(--space-3);
}

.empty-cell {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-8);
}

th.col-value,
td.col-value {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

/* Items details */
.items-details {
  position: relative;
}

.items-summary {
  cursor: pointer;
  color: var(--color-accent-text);
  font-weight: var(--weight-medium);
  list-style: none;
  user-select: none;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1);
  border-radius: var(--radius-sm);
  white-space: nowrap;
}

.items-summary::-webkit-details-marker {
  display: none;
}

.items-summary:hover {
  text-decoration: underline;
}

.items-summary:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.icon {
  width: var(--icon-size-sm);
  height: var(--icon-size-sm);
  flex-shrink: 0;
}

.chevron {
  transition: transform var(--duration) var(--ease);
}

.items-details[open] .chevron {
  transform: rotate(90deg);
}

.items-dropdown {
  position: absolute;
  top: 100%;
  left: 0;
  margin-top: var(--space-2);
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-md);
  padding: var(--space-3);
  z-index: var(--z-raised);
  min-width: var(--popover-width);
}

.item-entry {
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
  padding: var(--space-2);
  border-bottom: 1px solid var(--color-border);
}

.item-entry:last-child {
  border-bottom: none;
}

.item-name {
  font-size: var(--text-sm);
  font-weight: var(--weight-medium);
  color: var(--color-text);
}

.item-meta {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .chevron {
    transition: none;
  }
}
</style>

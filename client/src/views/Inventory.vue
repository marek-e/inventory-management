<template>
  <div class="inventory">
    <p class="page-subtitle">{{ t('inventory.description') }}</p>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="btn btn-secondary" @click="loadInventory">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else class="view-content" :class="{ refreshing: loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('inventory.stockLevels') }} ({{ rows.length }} {{ t('inventory.skus') }})</h3>
          <div class="search-box">
            <Search class="search-icon" aria-hidden="true" />
            <input
              v-model="searchQuery"
              type="search"
              :placeholder="t('inventory.searchPlaceholder')"
              :aria-label="t('inventory.searchLabel')"
              class="search-input"
            />
            <button
              v-if="searchQuery"
              type="button"
              @click="searchQuery = ''"
              class="clear-search"
              :aria-label="t('inventory.clearSearch')"
              :title="t('inventory.clearSearch')"
            >
              <X class="icon" aria-hidden="true" />
            </button>
          </div>
        </div>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('inventory.table.sku') }}</th>
                <th>{{ t('inventory.table.itemName') }}</th>
                <th>{{ t('inventory.table.category') }}</th>
                <th>{{ t('inventory.table.quantityOnHand') }}</th>
                <th>{{ t('inventory.table.reorderPoint') }}</th>
                <th>{{ t('inventory.table.unitCost') }}</th>
                <th>{{ t('inventory.table.totalValue') }}</th>
                <th>{{ t('inventory.table.location') }}</th>
                <th>{{ t('inventory.table.status') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="rows.length === 0">
                <td colspan="9" class="empty-cell">{{ t('inventory.empty') }}</td>
              </tr>
              <!-- The SKU button is the keyboard/screen-reader entry point; the row click is a mouse shortcut -->
              <tr v-for="row in rows" :key="row.item.id" class="clickable-row" @click="showItemDetail(row.item)">
                <td class="nowrap">
                  <button
                    type="button"
                    class="row-link"
                    :aria-label="t('inventory.viewDetails', { name: row.name })"
                    @click.stop="showItemDetail(row.item)"
                  >
                    {{ row.item.sku }}
                  </button>
                </td>
                <td>{{ row.name }}</td>
                <td>{{ categoryLabel(row.item.category) }}</td>
                <td>
                  <strong>{{ row.item.quantity_on_hand }}</strong>
                </td>
                <td>{{ row.item.reorder_point }}</td>
                <td class="nowrap">{{ formatCurrencyWithDecimals(row.item.unit_cost, currentCurrency, 2) }}</td>
                <td class="nowrap">
                  <strong>{{
                    formatCurrencyWithDecimals(row.item.quantity_on_hand * row.item.unit_cost, currentCurrency, 2)
                  }}</strong>
                </td>
                <td class="nowrap">{{ translateWarehouse(row.item.location) }}</td>
                <td>
                  <span :class="['badge', STATUS_CLASS[row.statusKey]]">
                    {{ t(`status.${row.statusKey}`) }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <InventoryDetailModal :is-open="showItemModal" :inventory-item="selectedItem" @close="showItemModal = false" />
  </div>
</template>

<script>
import { ref, shallowRef, onMounted, onBeforeUnmount, watch, computed } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'
import { Search, X } from '@lucide/vue'
import InventoryDetailModal from '../components/InventoryDetailModal.vue'

// Low stock first, then adequate, then in stock
const STATUS_ORDER = { lowStock: 0, adequate: 1, inStock: 2 }
const STATUS_CLASS = { lowStock: 'danger', adequate: 'warning', inStock: 'success' }

const CATEGORY_KEYS = {
  'Circuit Boards': 'categories.circuitBoards',
  Sensors: 'categories.sensors',
  Actuators: 'categories.actuators',
  Controllers: 'categories.controllers',
  'Power Supplies': 'categories.powerSupplies',
}

const getStockStatusKey = (item) => {
  if (item.quantity_on_hand <= item.reorder_point) return 'lowStock'
  if (item.quantity_on_hand <= item.reorder_point * 1.5) return 'adequate'
  return 'inStock'
}

export default {
  name: 'Inventory',
  components: {
    InventoryDetailModal,
    Search,
    X,
  },
  setup() {
    const { t, currentCurrency, translateProductName, translateWarehouse } = useI18n()

    const loaded = ref(false)
    const loading = ref(false)
    const error = ref(null)
    const items = shallowRef([])
    const searchQuery = ref('')

    // Modal state
    const showItemModal = ref(false)
    const selectedItem = ref(null)

    // Inventory has no time dimension: only warehouse and category apply
    const { selectedLocation, selectedCategory, getCurrentFilters } = useFilters()

    // Status and display name computed once per item, then filtered and sorted
    // (translateProductName reads the locale, so this recomputes on a language switch)
    const statusRows = computed(() =>
      items.value.map((item) => ({
        item,
        name: translateProductName(item.name),
        statusKey: getStockStatusKey(item),
      }))
    )

    const rows = computed(() => {
      const query = searchQuery.value.trim().toLowerCase()
      const filtered = query
        ? statusRows.value.filter(
            (row) =>
              row.item.name.toLowerCase().includes(query) ||
              row.name.toLowerCase().includes(query) ||
              row.item.sku.toLowerCase().includes(query)
          )
        : statusRows.value.slice()
      return filtered.sort((a, b) => STATUS_ORDER[a.statusKey] - STATUS_ORDER[b.statusKey])
    })

    const categoryLabels = computed(() => {
      const labels = {}
      for (const [category, key] of Object.entries(CATEGORY_KEYS)) labels[category] = t(key)
      return labels
    })
    const categoryLabel = (category) => categoryLabels.value[category] || category

    let controller = null

    const loadInventory = async () => {
      controller?.abort()
      const current = new AbortController()
      controller = current
      const { signal } = current

      loading.value = true
      error.value = null
      try {
        const filters = getCurrentFilters()
        const result = await api.getInventory({ warehouse: filters.warehouse, category: filters.category }, { signal })
        if (signal.aborted) return
        items.value = result
        loaded.value = true
      } catch (err) {
        if (isAbortError(err) || signal.aborted) return
        console.error('Failed to load inventory:', err)
        error.value = describeApiError(err)
      } finally {
        if (controller === current) {
          loading.value = false
          controller = null
        }
      }
    }

    watch([selectedLocation, selectedCategory], () => {
      loadInventory()
    })

    const showItemDetail = (item) => {
      selectedItem.value = item
      showItemModal.value = true
    }

    onMounted(loadInventory)
    onBeforeUnmount(() => controller?.abort())

    return {
      t,
      loaded,
      loading,
      error,
      searchQuery,
      rows,
      STATUS_CLASS,
      categoryLabel,
      showItemModal,
      selectedItem,
      showItemDetail,
      loadInventory,
      currentCurrency,
      formatCurrencyWithDecimals,
      translateWarehouse,
    }
  },
}
</script>

<style scoped>
.inventory {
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

.inventory .card {
  margin-bottom: 0;
}

.card-header {
  flex-wrap: wrap;
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
  flex: 0 1 40%;
  min-width: 0;
}

.search-icon {
  position: absolute;
  left: var(--space-3);
  width: var(--icon-size);
  height: var(--icon-size);
  color: var(--color-text-subtle);
  pointer-events: none;
}

.search-input {
  width: 100%;
  height: var(--control-height);
  padding: 0 var(--space-10);
  border: 1px solid var(--color-border-control);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--color-text);
  background: var(--color-surface);
  transition: border-color var(--duration-fast) var(--ease);
}

/* The clear button replaces the browser's own cancel control */
.search-input::-webkit-search-cancel-button {
  display: none;
}

.search-input:focus-visible {
  outline: none;
  border-color: var(--color-accent);
  box-shadow: var(--focus-ring);
}

.search-input::placeholder {
  color: var(--color-text-subtle);
}

.clear-search {
  position: absolute;
  right: var(--space-2);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--space-1);
  background: transparent;
  border: none;
  border-radius: var(--radius-sm);
  color: var(--color-text-subtle);
  cursor: pointer;
  transition: background-color var(--duration-fast) var(--ease);
}

.clear-search:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.clear-search:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.empty-cell {
  text-align: center;
  color: var(--color-text-muted);
  padding: var(--space-8);
}

.row-link {
  padding: 0;
  border: none;
  border-radius: var(--radius-sm);
  background: none;
  font: inherit;
  font-weight: var(--weight-semibold);
  color: var(--color-accent-text);
  cursor: pointer;
  text-align: left;
  white-space: nowrap;
}

.row-link:hover {
  text-decoration: underline;
}

.row-link:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

@media (max-width: 640px) {
  .search-box {
    flex-basis: 100%;
  }
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .search-input,
  .clear-search {
    transition: none;
  }
}
</style>

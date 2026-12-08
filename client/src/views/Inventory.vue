<template>
  <div class="inventory">
    <div class="page-header">
      <h2>{{ t('inventory.title') }}</h2>
      <p>{{ t('inventory.description') }}</p>
    </div>

    <div v-if="loading && loaded" class="refresh-indicator" role="status">{{ t('common.loading') }}</div>

    <div v-if="error" class="error error-block" role="alert">
      <span>{{ t(error.key, error.params) }}</span>
      <button type="button" class="retry-button" @click="loadInventory">{{ t('common.retry') }}</button>
    </div>
    <div v-else-if="!loaded" class="loading" role="status">{{ t('common.loading') }}</div>
    <div v-else class="view-content" :class="{ refreshing: loading }" :aria-busy="loading ? 'true' : 'false'">
      <div class="card">
        <div class="card-header">
          <h3 class="card-title">{{ t('inventory.stockLevels') }} ({{ rows.length }} {{ t('inventory.skus') }})</h3>
          <div class="search-box">
            <svg class="search-icon" aria-hidden="true" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
              <path fill-rule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clip-rule="evenodd" />
            </svg>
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
              <svg aria-hidden="true" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor">
                <path fill-rule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clip-rule="evenodd" />
              </svg>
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
              <tr
                v-for="row in rows"
                :key="row.item.id"
                class="clickable-row"
                @click="showItemDetail(row.item)"
              >
                <td>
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
                <td><strong>{{ row.item.quantity_on_hand }}</strong></td>
                <td>{{ row.item.reorder_point }}</td>
                <td>{{ formatCurrencyWithDecimals(row.item.unit_cost, currentCurrency, 2) }}</td>
                <td><strong>{{ formatCurrencyWithDecimals(row.item.quantity_on_hand * row.item.unit_cost, currentCurrency, 2) }}</strong></td>
                <td>{{ translateWarehouse(row.item.location) }}</td>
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

    <InventoryDetailModal
      :is-open="showItemModal"
      :inventory-item="selectedItem"
      @close="showItemModal = false"
    />
  </div>
</template>

<script>
import { ref, shallowRef, onMounted, onBeforeUnmount, watch, computed } from 'vue'
import { api, describeApiError, isAbortError } from '../api'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'
import { formatCurrencyWithDecimals } from '../utils/currency'
import InventoryDetailModal from '../components/InventoryDetailModal.vue'

// Low stock first, then adequate, then in stock
const STATUS_ORDER = { lowStock: 0, adequate: 1, inStock: 2 }
const STATUS_CLASS = { lowStock: 'danger', adequate: 'warning', inStock: 'success' }

const CATEGORY_KEYS = {
  'Circuit Boards': 'categories.circuitBoards',
  'Sensors': 'categories.sensors',
  'Actuators': 'categories.actuators',
  'Controllers': 'categories.controllers',
  'Power Supplies': 'categories.powerSupplies'
}

const getStockStatusKey = (item) => {
  if (item.quantity_on_hand <= item.reorder_point) return 'lowStock'
  if (item.quantity_on_hand <= item.reorder_point * 1.5) return 'adequate'
  return 'inStock'
}

export default {
  name: 'Inventory',
  components: {
    InventoryDetailModal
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
      items.value.map(item => ({
        item,
        name: translateProductName(item.name),
        statusKey: getStockStatusKey(item)
      }))
    )

    const rows = computed(() => {
      const query = searchQuery.value.trim().toLowerCase()
      const filtered = query
        ? statusRows.value.filter(row =>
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
        const result = await api.getInventory(
          { warehouse: filters.warehouse, category: filters.category },
          { signal }
        )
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
      translateWarehouse
    }
  }
}
</script>

<style scoped>
.inventory {
  position: relative;
}

.view-content {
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

.retry-button {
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

.retry-button:hover {
  background: #f1f5f9;
}

.page-header {
  margin-bottom: 1.5rem;
}

.page-header h2 {
  margin-bottom: 0.25rem;
}

.page-header p {
  color: #64748b;
  font-size: 0.875rem;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 1rem 1.5rem;
  padding: 1.25rem 1.5rem;
  border-bottom: 1px solid #e2e8f0;
}

.card-title {
  font-size: 1rem;
  font-weight: 600;
  color: #0f172a;
  margin: 0;
}

.search-box {
  position: relative;
  display: flex;
  align-items: center;
  flex: 0 1 300px;
  min-width: 200px;
}

.search-icon {
  position: absolute;
  left: 0.75rem;
  width: 18px;
  height: 18px;
  color: #64748b;
  pointer-events: none;
}

.search-input {
  width: 100%;
  padding: 0.5rem 2.5rem 0.5rem 2.5rem;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-size: 0.875rem;
  color: #0f172a;
  background: #f8fafc;
  transition: all 0.2s;
}

/* The clear button replaces the browser's own cancel control */
.search-input::-webkit-search-cancel-button {
  display: none;
}

.search-input:focus {
  border-color: #3b82f6;
  background: white;
  box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.25);
}

.search-input::placeholder {
  color: #64748b;
}

.clear-search {
  position: absolute;
  right: 0.5rem;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.25rem;
  background: transparent;
  border: none;
  border-radius: 4px;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
}

.clear-search:hover {
  background: #e2e8f0;
  color: #334155;
}

.clear-search svg {
  width: 18px;
  height: 18px;
}

.empty-cell {
  text-align: center;
  color: #64748b;
  padding: 2rem;
}

.clickable-row {
  cursor: pointer;
  transition: background-color 0.15s ease;
}

.clickable-row:hover {
  background: #eff6ff !important;
}

.row-link {
  padding: 0;
  border: none;
  border-radius: 4px;
  background: none;
  font: inherit;
  font-weight: 700;
  color: #1d4ed8;
  cursor: pointer;
  text-align: left;
}

.row-link:hover {
  text-decoration: underline;
}

@media (prefers-reduced-motion: reduce) {
  .view-content,
  .clickable-row,
  .search-input,
  .clear-search {
    transition: none;
  }
}
</style>

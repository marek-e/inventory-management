<template>
  <section
    v-if="visibleFilters.length"
    class="filters-bar"
    :aria-label="t('filters.title')"
  >
    <div class="filters-container">
      <div class="filters-grid">
        <div v-if="shows('period')" class="filter-group">
          <label for="filter-period">{{ t('filters.timePeriod') }}</label>
          <select id="filter-period" v-model="selectedPeriod" class="filter-select">
            <option value="all">{{ t('filters.allMonths') }}</option>
            <option v-for="month in months" :key="month.value" :value="month.value">
              {{ t(month.labelKey) }}
            </option>
          </select>
        </div>

        <div v-if="shows('location')" class="filter-group">
          <label for="filter-location">{{ t('filters.location') }}</label>
          <select id="filter-location" v-model="selectedLocation" class="filter-select">
            <option value="all">{{ t('filters.all') }}</option>
            <option value="San Francisco">{{ t('warehouses.sanFrancisco') }}</option>
            <option value="London">{{ t('warehouses.london') }}</option>
            <option value="Tokyo">{{ t('warehouses.tokyo') }}</option>
          </select>
        </div>

        <div v-if="shows('category')" class="filter-group">
          <label for="filter-category">{{ t('filters.category') }}</label>
          <select id="filter-category" v-model="selectedCategory" class="filter-select">
            <option value="all">{{ t('filters.all') }}</option>
            <option value="circuit boards">{{ t('categories.circuitBoards') }}</option>
            <option value="sensors">{{ t('categories.sensors') }}</option>
            <option value="actuators">{{ t('categories.actuators') }}</option>
            <option value="controllers">{{ t('categories.controllers') }}</option>
            <option value="power supplies">{{ t('categories.powerSupplies') }}</option>
          </select>
        </div>

        <div v-if="shows('status')" class="filter-group">
          <label for="filter-status">{{ t('filters.orderStatus') }}</label>
          <select id="filter-status" v-model="selectedStatus" class="filter-select">
            <option value="all">{{ t('filters.all') }}</option>
            <option value="delivered">{{ t('status.delivered') }}</option>
            <option value="shipped">{{ t('status.shipped') }}</option>
            <option value="processing">{{ t('status.processing') }}</option>
            <option value="backordered">{{ t('status.backordered') }}</option>
          </select>
        </div>
      </div>

      <button
        type="button"
        class="reset-filters-btn"
        :disabled="!hasVisibleActive"
        :aria-label="t('filters.reset')"
        :title="t('filters.reset')"
        @click="resetVisible"
      >
        <RotateCcw class="icon" aria-hidden="true" />
      </button>
    </div>
  </section>
</template>

<script>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { RotateCcw } from '@lucide/vue'
import { useFilters, FILTER_KEYS } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

const MONTH_KEYS = [
  'january', 'february', 'march', 'april', 'may', 'june',
  'july', 'august', 'september', 'october', 'november', 'december'
]
const months = MONTH_KEYS.map((name, index) => ({
  value: `2025-${String(index + 1).padStart(2, '0')}`,
  labelKey: `months.${name}`
}))

export default {
  name: 'FilterBar',
  components: { RotateCcw },
  setup() {
    const route = useRoute()
    const {
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      isAnyActive,
      resetFilters
    } = useFilters()

    const { t } = useI18n()

    // Only the filters the current view reads (route meta.filters, see main.js).
    const visibleFilters = computed(() => {
      const list = route.meta && route.meta.filters
      return Array.isArray(list) ? list.filter(key => FILTER_KEYS.includes(key)) : []
    })

    const shows = (key) => visibleFilters.value.includes(key)

    // Reset acts on what the user can see: a hidden filter that another page
    // uses is left alone and stays visible on that page.
    const hasVisibleActive = computed(() => isAnyActive(visibleFilters.value))
    const resetVisible = () => resetFilters(visibleFilters.value)

    return {
      t,
      months,
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      visibleFilters,
      shows,
      hasVisibleActive,
      resetVisible
    }
  }
}
</script>

<style scoped>
.filters-bar {
  min-width: 0;
}

.filters-container {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  flex-wrap: wrap;
  gap: var(--space-2);
}

.filters-grid {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: var(--space-2) var(--space-4);
}

.filter-group {
  display: flex;
  align-items: center;
  gap: var(--space-2);
  min-width: 0;
}

.filter-group label {
  font-size: var(--text-xs);
  font-weight: var(--weight-medium);
  color: var(--color-text-muted);
  white-space: nowrap;
}

.filter-select {
  height: var(--control-height-sm);
  padding: 0 var(--space-8) 0 var(--space-3);
  border: 1px solid var(--color-border-control);
  border-radius: var(--radius-md);
  font-size: var(--text-sm);
  color: var(--color-text);
  background-color: var(--color-surface);
  cursor: pointer;
  font-weight: var(--weight-medium);
  max-width: 100%;
}

.filter-select:hover {
  background-color: var(--color-surface-hover);
}

.filter-select:focus-visible,
.reset-filters-btn:focus-visible {
  outline: none;
  box-shadow: var(--focus-ring);
}

.reset-filters-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  width: var(--control-height-sm);
  height: var(--control-height-sm);
  background: transparent;
  border: none;
  border-radius: var(--radius-md);
  color: var(--color-text-muted);
  cursor: pointer;
  flex-shrink: 0;
  transition: background-color var(--duration-fast) var(--ease);
}

.reset-filters-btn:hover:not(:disabled) {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.reset-filters-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}

@media (max-width: 640px) {
  .filters-container {
    justify-content: flex-start;
    align-items: flex-end;
    width: 100%;
  }

  /* Two columns of stacked label + select; the reset button sits at the end. */
  .filters-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: var(--space-2) var(--space-3);
    flex: 1;
    min-width: 0;
  }

  .filter-group {
    flex-direction: column;
    align-items: stretch;
    gap: var(--space-1);
  }

  .filter-select {
    width: 100%;
  }
}
</style>

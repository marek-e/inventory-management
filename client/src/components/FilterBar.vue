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
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" aria-hidden="true" focusable="false">
          <path fill-rule="evenodd" d="M4 2a1 1 0 011 1v2.101a7.002 7.002 0 0111.601 2.566 1 1 0 11-1.885.666A5.002 5.002 0 005.999 7H9a1 1 0 010 2H4a1 1 0 01-1-1V3a1 1 0 011-1zm.008 9.057a1 1 0 011.276.61A5.002 5.002 0 0014.001 13H11a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0v-2.101a7.002 7.002 0 01-11.601-2.566 1 1 0 01.61-1.276z" clip-rule="evenodd" />
        </svg>
      </button>
    </div>
  </section>
</template>

<script>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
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
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
  padding: 0.75rem 0;
}

.filters-container {
  max-width: 1600px;
  margin: 0 auto;
  padding: 0 1.5rem;
  display: flex;
  align-items: center;
  gap: 1rem;
}

.filters-grid {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1rem;
  flex: 1;
  min-width: 0;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  min-width: 0;
}

.filter-group label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
  white-space: nowrap;
}

.filter-select {
  padding: 0.4rem 0.75rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.813rem;
  font-family: inherit;
  color: #0f172a;
  background: white;
  cursor: pointer;
  transition: border-color 0.2s;
  font-weight: 500;
  min-width: 140px;
  max-width: 100%;
}

.filter-select:hover {
  border-color: #94a3b8;
}

.filter-select:focus {
  border-color: #2563eb;
}

.reset-filters-btn {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0.4rem;
  background: white;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  color: #64748b;
  cursor: pointer;
  transition: all 0.2s;
  flex-shrink: 0;
}

.reset-filters-btn:hover:not(:disabled) {
  background: #f8fafc;
  border-color: #cbd5e1;
  color: #0f172a;
}

.reset-filters-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.reset-filters-btn svg {
  width: 18px;
  height: 18px;
}

@media (max-width: 1024px) {
  .filters-container {
    padding: 0 1.25rem;
  }
}

@media (max-width: 640px) {
  .filters-container {
    padding: 0 1rem;
    align-items: flex-end;
  }

  /* Two columns of stacked label + select; the reset button sits at the end. */
  .filters-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 0.5rem 0.75rem;
  }

  .filter-group {
    flex-direction: column;
    align-items: stretch;
    gap: 0.25rem;
  }

  .filter-select {
    min-width: 0;
    width: 100%;
  }
}
</style>

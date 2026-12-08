<template>
  <div v-if="visibleFilters.length" class="filters-bar">
    <div class="filters-container">
      <div class="filters-grid">
        <div v-if="visibleFilters.includes('period')" class="filter-group">
          <label for="filter-period">{{ t('filters.timePeriod') }}</label>
          <select id="filter-period" v-model="selectedPeriod" class="filter-select">
            <option value="all">{{ t('filters.allMonths') }}</option>
            <option value="2025-01">{{ t('months.january') }}</option>
            <option value="2025-02">{{ t('months.february') }}</option>
            <option value="2025-03">{{ t('months.march') }}</option>
            <option value="2025-04">{{ t('months.april') }}</option>
            <option value="2025-05">{{ t('months.may') }}</option>
            <option value="2025-06">{{ t('months.june') }}</option>
            <option value="2025-07">{{ t('months.july') }}</option>
            <option value="2025-08">{{ t('months.august') }}</option>
            <option value="2025-09">{{ t('months.september') }}</option>
            <option value="2025-10">{{ t('months.october') }}</option>
            <option value="2025-11">{{ t('months.november') }}</option>
            <option value="2025-12">{{ t('months.december') }}</option>
          </select>
        </div>

        <div v-if="visibleFilters.includes('location')" class="filter-group">
          <label for="filter-location">{{ t('filters.location') }}</label>
          <select id="filter-location" v-model="selectedLocation" class="filter-select">
            <option value="all">{{ t('filters.all') }}</option>
            <option value="San Francisco">{{ t('warehouses.sanFrancisco') }}</option>
            <option value="London">{{ t('warehouses.london') }}</option>
            <option value="Tokyo">{{ t('warehouses.tokyo') }}</option>
          </select>
        </div>

        <div v-if="visibleFilters.includes('category')" class="filter-group">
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

        <div v-if="visibleFilters.includes('status')" class="filter-group">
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
        v-if="activeVisible"
        type="button"
        class="reset-filters-btn"
        @click="resetFilters"
        :title="t('filters.reset')"
        :aria-label="t('filters.reset')"
      >
        <RotateCcw class="icon" aria-hidden="true" />
      </button>
    </div>
  </div>
</template>

<script>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { RotateCcw } from '@lucide/vue'
import { useFilters } from '../composables/useFilters'
import { useI18n } from '../composables/useI18n'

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
      hasActiveFilters,
      resetFilters
    } = useFilters()

    const { t } = useI18n()

    // Visibility only: which filters this route reads, and whether any of them is set
    const visibleFilters = computed(() => route.meta.filters || [])
    const activeVisible = computed(() => {
      const values = {
        period: selectedPeriod.value,
        location: selectedLocation.value,
        category: selectedCategory.value,
        status: selectedStatus.value
      }
      return visibleFilters.value.some((name) => values[name] !== 'all')
    })

    return {
      t,
      selectedPeriod,
      selectedLocation,
      selectedCategory,
      selectedStatus,
      hasActiveFilters,
      resetFilters,
      visibleFilters,
      activeVisible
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

.reset-filters-btn:hover {
  background: var(--color-surface-hover);
  color: var(--color-text);
}

.icon {
  width: var(--icon-size);
  height: var(--icon-size);
}
</style>

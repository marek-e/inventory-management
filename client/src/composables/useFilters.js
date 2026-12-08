import { ref, computed } from 'vue'

// Shared filter state (singleton pattern)
const selectedPeriod = ref('all')
const selectedLocation = ref('all')
const selectedCategory = ref('all')
const selectedStatus = ref('all')

// Filter names used in route `meta.filters` (see main.js), mapped to their state.
export const FILTER_KEYS = ['period', 'location', 'category', 'status']
const filterRefs = {
  period: selectedPeriod,
  location: selectedLocation,
  category: selectedCategory,
  status: selectedStatus,
}

export function useFilters() {
  // True when any of the given filters (default: all four) is not 'all'.
  const isAnyActive = (keys = FILTER_KEYS) => keys.some((key) => filterRefs[key] && filterRefs[key].value !== 'all')

  // Check if any filters are active
  const hasActiveFilters = computed(() => isAnyActive())

  // Reset the given filters (default: all four) to 'all'.
  const resetFilters = (keys = FILTER_KEYS) => {
    const list = Array.isArray(keys) ? keys : FILTER_KEYS
    for (const key of list) {
      if (filterRefs[key]) filterRefs[key].value = 'all'
    }
  }

  // Get current filters as an object for API calls
  const getCurrentFilters = () => {
    const filters = {
      warehouse: selectedLocation.value,
      category: selectedCategory.value,
      status: selectedStatus.value,
    }

    // Map period to month format for API
    if (selectedPeriod.value !== 'all') {
      filters.month = selectedPeriod.value
    }

    return filters
  }

  return {
    // State
    selectedPeriod,
    selectedLocation,
    selectedCategory,
    selectedStatus,

    // Computed
    hasActiveFilters,

    // Methods
    isAnyActive,
    resetFilters,
    getCurrentFilters,
  }
}

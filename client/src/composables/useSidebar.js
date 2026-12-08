import { ref, watch } from 'vue'

const STORAGE_KEY = 'app-sidebar-collapsed'

const collapsed = ref(localStorage.getItem(STORAGE_KEY) === 'true')
const drawerOpen = ref(false)

watch(collapsed, (value) => localStorage.setItem(STORAGE_KEY, String(value)))

export function useSidebar() {
  const toggleCollapsed = () => {
    collapsed.value = !collapsed.value
  }
  const openDrawer = () => {
    drawerOpen.value = true
  }
  const closeDrawer = () => {
    drawerOpen.value = false
  }
  return { collapsed, drawerOpen, toggleCollapsed, openDrawer, closeDrawer }
}

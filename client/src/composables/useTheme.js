import { ref, computed, watch } from 'vue'

// Keep in step with the inline script in client/index.html.
// `final` flips this; until then `system` resolves to light.
const DARK_READY = false
const STORAGE_KEY = 'app-theme'
const PREFERENCES = ['light', 'dark', 'system']

const stored = localStorage.getItem(STORAGE_KEY)
const preference = ref(PREFERENCES.includes(stored) ? stored : 'system')

const media = window.matchMedia('(prefers-color-scheme: dark)')
const systemDark = ref(media.matches)
media.addEventListener('change', (e) => {
  systemDark.value = e.matches
})

const resolved = computed(() => {
  if (preference.value === 'system') return DARK_READY && systemDark.value ? 'dark' : 'light'
  return preference.value
})

watch(preference, (value) => localStorage.setItem(STORAGE_KEY, value))
watch(
  resolved,
  (value) => {
    document.documentElement.dataset.theme = value
  },
  { immediate: true }
)

export function useTheme() {
  const setPreference = (value) => {
    if (PREFERENCES.includes(value)) preference.value = value
  }
  const cyclePreference = () => {
    const i = PREFERENCES.indexOf(preference.value)
    preference.value = PREFERENCES[(i + 1) % PREFERENCES.length]
  }
  return { preference, resolved, preferences: PREFERENCES, setPreference, cyclePreference }
}

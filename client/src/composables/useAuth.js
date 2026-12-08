import { ref, computed } from 'vue'
import { useI18n } from './useI18n'

// Demo identity only. These are deliberately fake placeholders (reserved
// example.com domain, 555-01xx fictional number range): a real app would load
// the signed-in user from an authenticated endpoint, never from the bundle.
const baseUserData = {
  id: 1,
  email: 'john.doe@example.com',
  phone: '+1 (555) 010-0199',
  avatar: null,
  joinDate: '2022-03-15',
}

// Mock tasks: the mutable state (status, removal) lives in one ref so it
// survives a language switch; only the titles are localized.
const mockTasks = ref([
  {
    id: 1,
    title: { en: 'Review Q4 inventory levels', ja: '第4四半期の在庫レベルを確認' },
    priority: 'high',
    dueDate: '2025-10-08',
    status: 'pending',
  },
  {
    id: 2,
    title: { en: 'Approve Tokyo warehouse orders', ja: '東京倉庫の注文を承認' },
    priority: 'medium',
    dueDate: '2025-10-06',
    status: 'pending',
  },
  {
    id: 3,
    title: { en: 'Update reorder points for Circuit Boards', ja: '回路基板の再注文点を更新' },
    priority: 'medium',
    dueDate: '2025-10-10',
    status: 'pending',
  },
  {
    id: 4,
    title: { en: 'Review monthly spending report', ja: '月次支出レポートを確認' },
    priority: 'low',
    dueDate: '2025-10-15',
    status: 'pending',
  },
])

// Mock current user data with language-aware fields
const createCurrentUser = () => {
  const { currentLocale } = useI18n()

  return computed(() => {
    const isJapanese = currentLocale.value === 'ja'
    const lang = isJapanese ? 'ja' : 'en'

    return {
      ...baseUserData,
      name: isJapanese ? '田中 太郎' : 'John Doe',
      jobTitle: isJapanese ? 'オペレーションマネージャー' : 'Operations Manager',
      department: isJapanese ? 'サプライチェーン運営部' : 'Supply Chain Operations',
      location: isJapanese ? 'サンフランシスコ' : 'San Francisco',
      tasks: mockTasks.value.map((task) => ({
        ...task,
        title: task.title[lang] || task.title.en,
      })),
    }
  })
}

const currentUser = createCurrentUser()

const isMockTask = (taskId) => mockTasks.value.some((task) => task.id === taskId)

const toggleMockTask = (taskId) => {
  const task = mockTasks.value.find((item) => item.id === taskId)
  if (task) task.status = task.status === 'pending' ? 'completed' : 'pending'
}

const removeMockTask = (taskId) => {
  mockTasks.value = mockTasks.value.filter((task) => task.id !== taskId)
}

export function useAuth() {
  const { t } = useI18n()
  const isAuthenticated = ref(true)

  const logout = () => {
    // Demo only: a real app would clear the session and redirect to login.
    window.alert(t('profile.logoutNotice'))
  }

  const getInitials = (name) => {
    return name
      .split(' ')
      .map((n) => n[0])
      .join('')
      .toUpperCase()
  }

  return {
    currentUser,
    isAuthenticated,
    logout,
    getInitials,
    isMockTask,
    toggleMockTask,
    removeMockTask,
  }
}

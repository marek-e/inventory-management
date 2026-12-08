import axios from 'axios'

// Base URL and API token come from Vite env (client/.env.local, never committed):
//   VITE_API_BASE_URL  defaults to the local dev server
//   VITE_API_TOKEN     sent as a Bearer token on every request when set; the
//                      server requires it on write endpoints when API_TOKEN is set
const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8001/api',
})

const API_TOKEN = import.meta.env.VITE_API_TOKEN
if (API_TOKEN) {
  http.defaults.headers.common.Authorization = `Bearer ${API_TOKEN}`
}

// Filters use 'all' for "no filter"; only real values become query params.
const FILTER_KEYS = ['warehouse', 'category', 'status', 'month']
function filterParams(filters = {}, keys = FILTER_KEYS) {
  const params = {}
  for (const key of keys) {
    const value = filters[key]
    if (value && value !== 'all') params[key] = value
  }
  return params
}

// Every GET takes an optional { signal } (AbortController) so a view can
// cancel a request that a newer filter change has made stale.
async function get(url, { params, signal } = {}) {
  const response = await http.get(url, { params, signal })
  return response.data
}

// True when the request was cancelled on purpose; callers should ignore it.
export function isAbortError(err) {
  return axios.isCancel(err) || err?.name === 'CanceledError' || err?.name === 'AbortError'
}

// Maps any API error to an i18n key under `errors.*` plus a detail string, so
// views can show a translated message instead of "Request failed with status code 500".
// Usage: const { key, params } = describeApiError(err); t(key, params)
export function describeApiError(err) {
  const status = err?.response?.status
  const rawDetail = err?.response?.data?.detail
  let detail = ''
  if (Array.isArray(rawDetail)) {
    detail = rawDetail
      .map((d) => {
        const field = Array.isArray(d.loc) ? d.loc.filter((p) => p !== 'body').join('.') : ''
        return field ? `${field}: ${d.msg}` : d.msg
      })
      .join('; ')
  } else if (typeof rawDetail === 'string') {
    detail = rawDetail
  }

  let key
  if (!err?.response) key = 'errors.network'
  else if (status === 401 || status === 403) key = 'errors.unauthorized'
  else if (status === 404) key = 'errors.notFound'
  else if (status === 409) key = 'errors.conflict'
  else if (status === 413) key = 'errors.tooLarge'
  else if (status === 400 || status === 422) key = 'errors.validation'
  else key = 'errors.server'

  return { key, params: { detail }, status }
}

export const api = {
  getInventory(filters = {}, { signal } = {}) {
    return get('/inventory', { params: filterParams(filters, ['warehouse', 'category']), signal })
  },

  getInventoryItem(id, { signal } = {}) {
    return get(`/inventory/${encodeURIComponent(id)}`, { signal })
  },

  getOrders(filters = {}, { signal } = {}) {
    return get('/orders', { params: filterParams(filters), signal })
  },

  // One page of orders plus the total match count (X-Total-Count header).
  async getOrdersPage(filters = {}, { limit = 50, offset = 0, signal } = {}) {
    const response = await http.get('/orders', {
      params: { ...filterParams(filters), limit, offset },
      signal,
    })
    const total = Number(response.headers['x-total-count'])
    return {
      items: response.data,
      total: Number.isFinite(total) ? total : response.data.length,
    }
  },

  getOrder(id, { signal } = {}) {
    return get(`/orders/${encodeURIComponent(id)}`, { signal })
  },

  getDemandForecasts({ signal } = {}) {
    return get('/demand', { signal })
  },

  getBacklog({ signal } = {}) {
    return get('/backlog', { signal })
  },

  getDashboardSummary(filters = {}, { signal } = {}) {
    return get('/dashboard/summary', { params: filterParams(filters), signal })
  },

  // Order aggregates computed on the server so the Dashboard does not have to
  // download every order. Shape: see GET /api/dashboard/order-stats in server/main.py.
  getDashboardOrderStats(filters = {}, { signal } = {}) {
    return get('/dashboard/order-stats', { params: filterParams(filters), signal })
  },

  getSpendingSummary({ signal } = {}) {
    return get('/spending/summary', { signal })
  },

  getMonthlySpending({ signal } = {}) {
    return get('/spending/monthly', { signal })
  },

  getCategorySpending({ signal } = {}) {
    return get('/spending/categories', { signal })
  },

  getTransactions({ signal } = {}) {
    return get('/spending/transactions', { signal })
  },

  getQuarterlyReports(filters = {}, { signal } = {}) {
    return get('/reports/quarterly', { params: filterParams(filters), signal })
  },

  getMonthlyTrends(filters = {}, { signal } = {}) {
    return get('/reports/monthly-trends', { params: filterParams(filters), signal })
  },

  getTasks({ signal } = {}) {
    return get('/tasks', { signal })
  },

  async createTask(taskData) {
    const response = await http.post('/tasks', taskData)
    return response.data
  },

  async deleteTask(taskId) {
    const response = await http.delete(`/tasks/${encodeURIComponent(taskId)}`)
    return response.data
  },

  async toggleTask(taskId) {
    const response = await http.patch(`/tasks/${encodeURIComponent(taskId)}`)
    return response.data
  },

  async createPurchaseOrder(purchaseOrderData) {
    const response = await http.post('/purchase-orders', purchaseOrderData)
    return response.data
  },

  getPurchaseOrderByBacklogItem(backlogItemId, { signal } = {}) {
    return get(`/purchase-orders/${encodeURIComponent(backlogItemId)}`, { signal })
  },

  getRestockRecommendations(budget, { signal } = {}) {
    return get('/restocking/recommendations', { params: { budget }, signal })
  },

  async createRestockOrder(payload) {
    const response = await http.post('/restock-orders', payload)
    return response.data
  },

  getRestockOrders({ signal } = {}) {
    return get('/restock-orders', { signal })
  },
}

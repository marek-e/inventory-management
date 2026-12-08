import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
// The landing page stays in the entry chunk so `/` renders without a second
// round trip; every other view is split into its own lazily loaded chunk.
import Dashboard from './views/Dashboard.vue'

// Route order is nav order. `meta.navKey` is the nav label (t() key) and
// `meta.filters` lists the global filters the view actually reads (any of
// period, location, category, status); FilterBar shows only those.
export const routes = [
  {
    path: '/',
    name: 'dashboard',
    component: Dashboard,
    meta: { navKey: 'nav.overview', filters: ['period', 'location', 'category', 'status'] }
  },
  {
    path: '/inventory',
    name: 'inventory',
    component: () => import('./views/Inventory.vue'),
    meta: { navKey: 'nav.inventory', filters: ['location', 'category'] }
  },
  {
    path: '/orders',
    name: 'orders',
    component: () => import('./views/Orders.vue'),
    meta: { navKey: 'nav.orders', filters: ['period', 'location', 'category', 'status'] }
  },
  {
    path: '/spending',
    name: 'spending',
    component: () => import('./views/Spending.vue'),
    meta: { navKey: 'nav.finance', filters: ['period'] }
  },
  {
    path: '/demand',
    name: 'demand',
    component: () => import('./views/Demand.vue'),
    meta: { navKey: 'nav.demandForecast', filters: ['location', 'category'] }
  },
  {
    path: '/restocking',
    name: 'restocking',
    component: () => import('./views/Restocking.vue'),
    meta: { navKey: 'nav.restocking', filters: [] }
  },
  {
    path: '/reports',
    name: 'reports',
    component: () => import('./views/Reports.vue'),
    meta: { navKey: 'nav.reports', filters: ['period', 'location', 'category', 'status'] }
  },
  // Unknown URLs land on the overview instead of an empty shell.
  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    return savedPosition || { top: 0 }
  }
})

// A lazily loaded chunk can disappear after a redeploy; reload the target URL
// so the browser fetches the new build instead of leaving a blank page. The
// session flag stops a reload loop if the chunk is missing for another reason.
const CHUNK_RELOAD_FLAG = 'chunk-reload'
router.onError((error, to) => {
  const message = String(error && error.message)
  const isChunkError = /Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module/i.test(message)
  if (isChunkError && !sessionStorage.getItem(CHUNK_RELOAD_FLAG)) {
    sessionStorage.setItem(CHUNK_RELOAD_FLAG, '1')
    window.location.assign(to.fullPath)
  }
})
router.afterEach(() => sessionStorage.removeItem(CHUNK_RELOAD_FLAG))

const app = createApp(App)
app.use(router)
app.mount('#app')

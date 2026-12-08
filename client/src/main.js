import './styles/tokens.css'
import './styles/base.css'
import { createApp } from 'vue'
import { createRouter, createWebHistory } from 'vue-router'
import App from './App.vue'
import Dashboard from './views/Dashboard.vue'
import Inventory from './views/Inventory.vue'
import Orders from './views/Orders.vue'
import Demand from './views/Demand.vue'
import Restocking from './views/Restocking.vue'
import Spending from './views/Spending.vue'
import Reports from './views/Reports.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', component: Dashboard, meta: { navKey: 'nav.overview', titleKey: 'dashboard.title', icon: 'LayoutDashboard', filters: ['period', 'location', 'category', 'status'] } },
    { path: '/inventory', component: Inventory, meta: { navKey: 'nav.inventory', titleKey: 'inventory.title', icon: 'Package', filters: ['location', 'category'] } },
    { path: '/orders', component: Orders, meta: { navKey: 'nav.orders', titleKey: 'orders.title', icon: 'ShoppingCart', filters: ['period', 'location', 'category', 'status'] } },
    { path: '/spending', component: Spending, meta: { navKey: 'nav.finance', titleKey: 'finance.title', icon: 'Wallet', filters: ['period'] } },
    { path: '/demand', component: Demand, meta: { navKey: 'nav.demandForecast', titleKey: 'demand.title', icon: 'TrendingUp', filters: ['location', 'category'] } },
    { path: '/restocking', component: Restocking, meta: { navKey: 'nav.restocking', titleKey: 'restocking.title', icon: 'PackagePlus', filters: [] } },
    { path: '/reports', component: Reports, meta: { navKey: 'nav.reports', titleKey: 'reports.title', icon: 'BarChart3', filters: [] } }
  ]
})

const app = createApp(App)
app.use(router)
app.mount('#app')

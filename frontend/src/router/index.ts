import { createRouter, createWebHistory } from 'vue-router'

import DashboardView from '../views/DashboardView.vue'
import ImportView from '../views/ImportView.vue'
import ProductWorkbenchView from '../views/ProductWorkbenchView.vue'
import SettingsView from '../views/SettingsView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'dashboard',
      component: DashboardView,
      meta: { title: '运营大盘' },
    },
    {
      path: '/products/:id',
      name: 'product-workbench',
      component: ProductWorkbenchView,
      meta: { title: '商品工作台' },
    },
    {
      path: '/import',
      name: 'import',
      component: ImportView,
      meta: { title: '批量导入' },
    },
    {
      path: '/settings',
      name: 'settings',
      component: SettingsView,
      meta: { title: '系统配置' },
    },
  ],
})

export default router

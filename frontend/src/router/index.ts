import { createRouter, createWebHistory } from 'vue-router'

import DashboardView from '../views/DashboardView.vue'
import ProductWorkbenchView from '../views/ProductWorkbenchView.vue'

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
  ],
})

export default router

import { createRouter, createWebHashHistory } from 'vue-router'

const routes = [
  { path: '/', redirect: '/home' },
  { path: '/login', component: () => import('../views/LoginView.vue') },
  { path: '/home', component: () => import('../views/HomeView.vue') },
  { path: '/publish', component: () => import('../views/PublishView.vue') },
  { path: '/item/:id', component: () => import('../views/ItemDetailView.vue') },
  { path: '/mine', component: () => import('../views/MineView.vue') },
  { path: '/admin', component: () => import('../views/AdminView.vue') },
]

const router = createRouter({ history: createWebHashHistory(), routes })

router.beforeEach((to) => {
  const token = localStorage.getItem('shihui_token')
  const needAuth = to.path !== '/login'
  if (needAuth && !token) return '/login'
  return true
})

export default router

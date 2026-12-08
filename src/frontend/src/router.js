import { createRouter, createWebHistory } from 'vue-router'

import { store } from './store'
import Login from './views/Login.vue'
import Lobby from './views/Lobby.vue'
import RoomView from './views/RoomView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/lobby' },
    { path: '/login', name: 'login', component: Login },
    { path: '/lobby', name: 'lobby', component: Lobby, meta: { auth: true } },
    { path: '/room/:id', name: 'room', component: RoomView, meta: { auth: true } },
    { path: '/:pathMatch(.*)*', redirect: '/lobby' },
  ],
})

router.beforeEach((to) => {
  if (to.meta.auth && !store.token) return { name: 'login' }
  if (to.name === 'login' && store.token) return { name: 'lobby' }
  return true
})

export default router

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { clearAuth, store } from './store'

const router = useRouter()
const user = computed(() => store.user)

function logout() {
  clearAuth()
  router.push('/login')
}
</script>

<template>
  <div class="app">
    <header class="topbar">
      <div class="brand" @click="router.push('/lobby')">
        <span class="brand-mark">谜</span>
        <span class="brand-name">谜境</span>
        <span class="brand-sub">动态剧本 · 对抗推理</span>
      </div>
      <div v-if="user" class="topbar-right">
        <span class="role-tag">{{ user.role === 'admin' ? '管理员' : '玩家' }}</span>
        <span class="user-name">{{ user.username }}</span>
        <span class="score">积分 {{ user.score }}</span>
        <button class="btn ghost" @click="logout">退出</button>
      </div>
    </header>

    <main class="page">
      <router-view />
    </main>
  </div>
</template>

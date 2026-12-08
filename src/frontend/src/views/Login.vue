<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import api, { errText } from '../api'
import { setAuth } from '../store'

const router = useRouter()
const mode = ref('login')
const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')

function switchMode(next) {
  mode.value = next
  error.value = ''
}

async function submit() {
  if (loading.value) return
  error.value = ''
  const name = username.value.trim()
  if (name.length < 3) {
    error.value = '用户名至少 3 个字符'
    return
  }
  if (password.value.length < 6) {
    error.value = '密码至少 6 个字符'
    return
  }

  loading.value = true
  try {
    const url = mode.value === 'login' ? '/auth/login' : '/auth/register'
    const { data } = await api.post(url, { username: name, password: password.value })
    setAuth(data.access_token, data.user)
    router.push('/lobby')
  } catch (err) {
    error.value = errText(err)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-wrap">
    <div class="panel login-card">
      <h1>谜境</h1>
      <p class="sub">在 AI 编织的悬案里，找出唯一真相</p>

      <div class="login-tabs">
        <button :class="{ active: mode === 'login' }" @click="switchMode('login')">登录</button>
        <button :class="{ active: mode === 'register' }" @click="switchMode('register')">注册</button>
      </div>

      <form class="login-form" @submit.prevent="submit">
        <label>
          用户名
          <input v-model="username" autocomplete="username" placeholder="3-32 个字符" />
        </label>
        <label>
          密码
          <input
            v-model="password"
            type="password"
            :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
            placeholder="至少 6 位"
          />
        </label>
        <button class="btn primary" type="submit" :disabled="loading">
          {{ loading ? '请稍候…' : mode === 'login' ? '进入谜境' : '注册并进入' }}
        </button>
        <p v-if="error" class="error">{{ error }}</p>
      </form>

      <p class="login-foot">管理员账号由后端首次启动自动创建（默认 admin / admin123）。</p>
    </div>
  </div>
</template>

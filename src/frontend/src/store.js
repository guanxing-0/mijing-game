import { reactive } from 'vue'

import api from './api'

function readUser() {
  try {
    return JSON.parse(localStorage.getItem('mijing_user') || 'null')
  } catch {
    return null
  }
}

export const store = reactive({
  token: localStorage.getItem('mijing_token') || '',
  user: readUser(),
})

export function setAuth(token, user) {
  store.token = token
  store.user = user
  localStorage.setItem('mijing_token', token)
  localStorage.setItem('mijing_user', JSON.stringify(user))
}

export function clearAuth() {
  store.token = ''
  store.user = null
  localStorage.removeItem('mijing_token')
  localStorage.removeItem('mijing_user')
}

export async function refreshMe() {
  if (!store.token) return null
  const { data } = await api.get('/auth/me')
  store.user = data
  localStorage.setItem('mijing_user', JSON.stringify(data))
  return data
}

import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 45000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('mijing_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const url = error.config?.url || ''
    if (status === 401 && !url.includes('/auth/login') && !url.includes('/auth/register')) {
      localStorage.removeItem('mijing_token')
      localStorage.removeItem('mijing_user')
      if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
      }
    }
    return Promise.reject(error)
  },
)

export function errText(error) {
  const detail = error?.response?.data?.detail
  if (!detail) return error?.message || '请求失败，请稍后重试'
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail.map((item) => item.msg || String(item)).join('；')
  return String(detail)
}

export default api

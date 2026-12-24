import axios from 'axios'

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
})

// Attach JWT from localStorage on every request
api.interceptors.request.use((config) => {
  if (typeof window !== 'undefined') {
    const token = localStorage.getItem('untangle_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
  }
  return config
})

// An expired or invalid session sends the stylist back to login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const sentToken = err.config?.headers?.Authorization
    if (typeof window !== 'undefined' && err.response?.status === 401 && sentToken) {
      localStorage.removeItem('untangle_token')
      localStorage.removeItem('untangle_user')
      if (window.location.pathname !== '/login') window.location.assign('/login')
    }
    return Promise.reject(err)
  },
)

// FastAPI returns `detail` as a string for HTTPException and as a list for validation errors
export function errorMessage(err, fallback) {
  const detail = err.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail[0]?.msg) return detail[0].msg.replace(/^Value error, /, '')
  return fallback
}

export default api

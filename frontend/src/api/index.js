import axios from 'axios'
import { ElMessage } from 'element-plus'

const api = axios.create({ baseURL: '/api/v1', timeout: 60000 })

api.interceptors.request.use((cfg) => {
  const token = localStorage.getItem('shihui_token')
  if (token) cfg.headers.Authorization = `Bearer ${token}`
  return cfg
})

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const detail = err.response?.data?.detail ?? err.message ?? '请求失败'
    ElMessage.error(typeof detail === 'string' ? detail : JSON.stringify(detail))
    if (err.response?.status === 401) {
      localStorage.removeItem('shihui_token')
      window.location.hash = '#/login'
    }
    return Promise.reject(err)
  }
)

export default {
  // ── auth ──
  register: (d) => api.post('/auth/register', d),
  login: (d) => api.post('/auth/login', d),
  me: () => api.get('/auth/me'),

  // ── items ──
  publish: (fd) => api.post('/items', fd),
  detect: (fd) => api.post('/items/detect', fd),
  listItems: (params) => api.get('/items', { params }),
  getItem: (id) => api.get(`/items/${id}`),
  search: (q) => api.get('/items/search', { params: { q } }),
  categories: () => api.get('/items/categories'),

  // ── claims ──
  createClaim: (d) => api.post('/claims', d),
  answerClaim: (id, answers) => api.post(`/claims/${id}/answer`, { answers }),
  myClaims: () => api.get('/claims'),

  // ── matches & messages ──
  myMatches: () => api.get('/matches'),
  myMessages: () => api.get('/messages'),
  markRead: (id) => api.post(`/messages/${id}/read`),

  // ── admin ──
  stats: () => api.get('/admin/stats'),
  adminItems: () => api.get('/admin/items'),
  adminDeleteItem: (id) => api.delete(`/admin/items/${id}`),
}

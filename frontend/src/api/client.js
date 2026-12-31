import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('ecocity_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error?.response?.status === 401 && !window.location.pathname.startsWith('/login')) {
      localStorage.removeItem('ecocity_token')
      localStorage.removeItem('ecocity_user')
      window.dispatchEvent(new CustomEvent('ecocity:unauthorized'))
    }
    return Promise.reject(error)
  }
)

export const authAPI = {
  login: (data) => api.post('/auth/login', data),
  register: (data) => api.post('/auth/register', data),
  me: () => api.get('/auth/me'),
}

export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
  getCharts: () => api.get('/dashboard/charts'),
  getCategories: () => api.get('/dashboard/categories'),
}

export const wasteAPI = {
  list: (params) => api.get('/waste', { params }),
  get: (id) => api.get(`/waste/${id}`),
  create: (data) => api.post('/waste', data),
  update: (id, data) => api.put(`/waste/${id}`, data),
  remove: (id) => api.delete(`/waste/${id}`),
}

export const mlAPI = {
  classify: (data) => api.post('/ml/classify', data),
  predict: (data) => api.post('/ml/predict', data),
  clusterZone: (data) => api.post('/ml/cluster-zone', data),
  evaluation: () => api.get('/ml/evaluation'),
}

export const aiAPI = {
  status: () => api.get('/ai/status'),
  chat: (data) => api.post('/ai/chat', data),
  generateReport: (data) => api.post('/ai/generate-report', data),
  listReports: () => api.get('/ai/reports'),
  getReport: (id) => api.get(`/ai/reports/${id}`),
  updateReport: (id, data) => api.put(`/ai/reports/${id}`, data),
  deleteReport: (id) => api.delete(`/ai/reports/${id}`),
  recommendations: (data) => api.post('/ai/recommendations', data),
}

export const categoriesAPI = {
  list: () => api.get('/categories'),
  get: (id) => api.get(`/categories/${id}`),
  create: (data) => api.post('/categories', data),
  update: (id, data) => api.put(`/categories/${id}`, data),
  remove: (id) => api.delete(`/categories/${id}`),
}

export const etlAPI = {
  upload: (file, loadToDb = true) => {
    const formData = new FormData()
    formData.append('file', file)
    return api.post(`/etl/upload?load_to_db=${loadToDb}`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  status: () => api.get('/etl/status'),
  getJob: (jobId) => api.get(`/etl/jobs/${jobId}`),
  deleteJob: (jobId) => api.delete(`/etl/jobs/${jobId}`),
  download: (jobId = null) =>
    api.get('/etl/download', {
      params: jobId ? { job_id: jobId } : {},
      responseType: 'blob',
    }),
  downloadSample: () =>
    api.get('/etl/sample-csv', {
      responseType: 'blob',
    }),
  pysparkStatus: () => api.get('/etl/pyspark/status'),
  runPyspark: () => api.post('/etl/pyspark/run'),
  downloadPyspark: (artifact = 'cleaned') =>
    api.get('/etl/pyspark/download', {
      params: { artifact },
      responseType: 'blob',
    }),
}

export const usersAPI = {
  list: () => api.get('/users'),
  get: (id) => api.get(`/users/${id}`),
  create: (data) => api.post('/users', data),
  update: (id, data) => api.put(`/users/${id}`, data),
  remove: (id) => api.delete(`/users/${id}`),
}

export const healthAPI = {
  check: () => api.get('/health'),
}

export default api

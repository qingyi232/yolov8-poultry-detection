import request from '../utils/request'

// 认证相关
export const login = (data) => request.post('/auth/login', data)
export const getUserInfo = () => request.get('/auth/info')
export const getUsers = () => request.get('/auth/users')
export const createUser = (data) => request.post('/auth/users', data)
export const updateUser = (id, data) => request.put(`/auth/users/${id}`, data)
export const deleteUser = (id) => request.delete(`/auth/users/${id}`)
export const changePassword = (data) => request.post('/auth/change-password', data)

// 仪表盘
export const getDashboardStats = () => request.get('/dashboard/stats')
export const getBehaviorDistribution = () => request.get('/dashboard/behavior-distribution')
export const getRecentAlerts = () => request.get('/dashboard/recent-alerts')
export const getRecentTasks = () => request.get('/dashboard/recent-tasks')
export const getConfidenceStats = () => request.get('/dashboard/confidence-stats')

// 视频管理
export const getVideos = (params) => request.get('/video/list', { params })
export const uploadVideo = (formData) => request.post('/video/upload', formData, {
  headers: { 'Content-Type': 'multipart/form-data' }
})
export const deleteVideo = (id) => request.delete(`/video/${id}`)

// 检测任务
export const getTasks = (params) => request.get('/detection/tasks', { params })
export const createTask = (data) => request.post('/detection/tasks', data)
export const getTaskDetail = (id) => request.get(`/detection/tasks/${id}`)
export const getResults = (params) => request.get('/detection/results', { params })
export const getStatistics = (params) => request.get('/detection/statistics', { params })
export const getTrend = () => request.get('/detection/trend')

// 告警管理
export const getAlerts = (params) => request.get('/alert/list', { params })
export const markAlertRead = (id) => request.put(`/alert/${id}/read`)
export const handleAlert = (id) => request.put(`/alert/${id}/handle`)
export const batchReadAlerts = () => request.put('/alert/batch-read')
export const getAlertStats = () => request.get('/alert/stats')

// 系统管理
export const getSystemLogs = (params) => request.get('/system/logs', { params })
export const getCameras = () => request.get('/system/cameras')
export const createCamera = (data) => request.post('/system/cameras', data)
export const updateCamera = (id, data) => request.put(`/system/cameras/${id}`, data)
export const deleteCamera = (id) => request.delete(`/system/cameras/${id}`)

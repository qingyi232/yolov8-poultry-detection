import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { title: '登录' }
  },
  {
    path: '/',
    component: () => import('../layout/MainLayout.vue'),
    redirect: '/dashboard',
    children: [
      {
        path: 'dashboard',
        name: 'Dashboard',
        component: () => import('../views/Dashboard.vue'),
        meta: { title: '数据看板', icon: 'DataBoard' }
      },
      {
        path: 'video',
        name: 'Video',
        component: () => import('../views/VideoManage.vue'),
        meta: { title: '视频管理', icon: 'VideoCamera' }
      },
      {
        path: 'detection',
        name: 'Detection',
        component: () => import('../views/DetectionTask.vue'),
        meta: { title: '行为检测', icon: 'Search' }
      },
      {
        path: 'results',
        name: 'Results',
        component: () => import('../views/DetectionResults.vue'),
        meta: { title: '检测结果', icon: 'DataAnalysis' }
      },
      {
        path: 'alerts',
        name: 'Alerts',
        component: () => import('../views/AlertManage.vue'),
        meta: { title: '告警管理', icon: 'Bell' }
      },
      {
        path: 'analysis',
        name: 'Analysis',
        component: () => import('../views/DataAnalysis.vue'),
        meta: { title: '数据分析', icon: 'TrendCharts' }
      },
      {
        path: 'cameras',
        name: 'Cameras',
        component: () => import('../views/CameraManage.vue'),
        meta: { title: '摄像头管理', icon: 'Camera' }
      },
      {
        path: 'users',
        name: 'Users',
        component: () => import('../views/UserManage.vue'),
        meta: { title: '用户管理', icon: 'User' }
      },
      {
        path: 'logs',
        name: 'Logs',
        component: () => import('../views/SystemLogs.vue'),
        meta: { title: '系统日志', icon: 'Document' }
      }
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || ''} - 鸡只行为检测系统`
  const token = localStorage.getItem('token')
  if (to.path !== '/login' && !token) {
    next('/login')
  } else {
    next()
  }
})

export default router

<template>
  <div class="main-layout">
    <el-aside :width="isCollapse ? '64px' : '220px'" class="sidebar">
      <div class="logo-area">
        <span class="logo-icon">🐔</span>
        <span v-show="!isCollapse" class="logo-text">鸡只行为检测</span>
      </div>
      <el-menu
        :default-active="currentRoute"
        :collapse="isCollapse"
        router
        class="sidebar-menu"
        background-color="transparent"
        text-color="#c8e6c9"
        active-text-color="#ffffff"
      >
        <el-menu-item index="/dashboard">
          <el-icon><DataBoard /></el-icon>
          <template #title>数据看板</template>
        </el-menu-item>
        <el-menu-item index="/video">
          <el-icon><VideoCamera /></el-icon>
          <template #title>视频管理</template>
        </el-menu-item>
        <el-menu-item index="/detection">
          <el-icon><Search /></el-icon>
          <template #title>行为检测</template>
        </el-menu-item>
        <el-menu-item index="/results">
          <el-icon><DataAnalysis /></el-icon>
          <template #title>检测结果</template>
        </el-menu-item>
        <el-menu-item index="/alerts">
          <el-icon><Bell /></el-icon>
          <template #title>告警管理</template>
        </el-menu-item>
        <el-menu-item index="/analysis">
          <el-icon><TrendCharts /></el-icon>
          <template #title>数据分析</template>
        </el-menu-item>
        <el-sub-menu index="system">
          <template #title>
            <el-icon><Setting /></el-icon>
            <span>系统管理</span>
          </template>
          <el-menu-item index="/cameras">摄像头管理</el-menu-item>
          <el-menu-item index="/users">用户管理</el-menu-item>
          <el-menu-item index="/logs">系统日志</el-menu-item>
        </el-sub-menu>
      </el-menu>
    </el-aside>

    <div class="main-content">
      <el-header class="top-header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="isCollapse = !isCollapse">
            <Fold v-if="!isCollapse" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-badge :value="unreadAlerts" :hidden="unreadAlerts === 0" class="alert-badge">
            <el-icon class="header-icon" @click="$router.push('/alerts')"><Bell /></el-icon>
          </el-badge>
          <el-dropdown trigger="click" @command="handleCommand">
            <div class="user-info">
              <el-avatar :size="32" class="user-avatar">
                {{ userStore.realName?.charAt(0) || 'U' }}
              </el-avatar>
              <span class="user-name">{{ userStore.realName || userStore.username }}</span>
              <el-icon><ArrowDown /></el-icon>
            </div>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item disabled>
                  <el-tag size="small" type="success">{{ roleMap[userStore.role] || userStore.role }}</el-tag>
                  {{ userStore.username }}
                </el-dropdown-item>
                <el-dropdown-item divided command="logout">
                  <el-icon><SwitchButton /></el-icon> 退出登录
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <el-main class="page-main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../stores/user'
import { getDashboardStats } from '../api'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const isCollapse = ref(false)
const unreadAlerts = ref(0)

const roleMap = { admin: '管理员', operator: '操作员', viewer: '观察员' }
const currentRoute = computed(() => route.path)
const currentTitle = computed(() => route.meta.title || '')

const handleCommand = (cmd) => {
  if (cmd === 'logout') {
    userStore.logout()
    router.push('/login')
  }
}

onMounted(async () => {
  try {
    const res = await getDashboardStats()
    unreadAlerts.value = res.data.unread_alerts || 0
  } catch (e) {}
})
</script>

<style lang="scss" scoped>
.main-layout {
  display: flex;
  height: 100vh;
  overflow: hidden;
}

.sidebar {
  background: linear-gradient(180deg, #1b5e20 0%, #2d8a4e 100%);
  transition: width 0.3s;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  box-shadow: 2px 0 12px rgba(27, 94, 32, 0.15);
}

.logo-area {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  border-bottom: 1px solid rgba(255,255,255,0.1);
  flex-shrink: 0;

  .logo-icon {
    font-size: 28px;
  }

  .logo-text {
    font-size: 16px;
    font-weight: 700;
    color: #fff;
    white-space: nowrap;
  }
}

.sidebar-menu {
  border-right: none;
  flex: 1;
  overflow-y: auto;

  :deep(.el-menu-item) {
    border-radius: 8px;
    margin: 4px 8px;
    height: 44px;

    &.is-active {
      background: rgba(255,255,255,0.18) !important;
      color: #fff !important;
    }

    &:hover {
      background: rgba(255,255,255,0.1) !important;
    }
  }

  :deep(.el-sub-menu__title) {
    border-radius: 8px;
    margin: 4px 8px;
    color: #c8e6c9 !important;

    &:hover {
      background: rgba(255,255,255,0.1) !important;
    }
  }
}

.main-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f5f8f5;
}

.top-header {
  height: 60px;
  background: #fff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;

  .collapse-btn {
    font-size: 20px;
    cursor: pointer;
    color: #4a5c4b;
    transition: color 0.2s;
    &:hover { color: #2d8a4e; }
  }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 20px;

  .header-icon {
    font-size: 20px;
    cursor: pointer;
    color: #4a5c4b;
    &:hover { color: #2d8a4e; }
  }
}

.user-info {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;

  .user-avatar {
    background: linear-gradient(135deg, #2d8a4e, #66bb6a);
    color: #fff;
    font-size: 14px;
  }

  .user-name {
    font-size: 14px;
    color: #2c3e2d;
  }
}

.page-main {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
}
</style>

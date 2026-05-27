<template>
  <div class="login-page">
    <div class="login-bg">
      <img src="https://images.unsplash.com/photo-1548550023-2bdb3c5beed7?w=1920&q=80" alt="farm" class="bg-image" />
      <div class="bg-overlay"></div>
    </div>
    <div class="login-container">
      <div class="login-left">
        <div class="brand-info">
          <div class="brand-icon">🐔</div>
          <h1>养殖场鸡只行为检测系统</h1>
          <p class="brand-desc">基于YOLOv8深度学习的智能监测平台</p>
          <div class="feature-list">
            <div class="feature-item">
              <el-icon><Monitor /></el-icon>
              <span>实时视频监控与行为识别</span>
            </div>
            <div class="feature-item">
              <el-icon><DataAnalysis /></el-icon>
              <span>五种行为智能分类检测</span>
            </div>
            <div class="feature-item">
              <el-icon><Bell /></el-icon>
              <span>异常行为自动预警通知</span>
            </div>
            <div class="feature-item">
              <el-icon><TrendCharts /></el-icon>
              <span>数据可视化分析报表</span>
            </div>
          </div>
        </div>
      </div>
      <div class="login-right">
        <div class="login-form-wrapper">
          <h2>欢迎登录</h2>
          <p class="login-subtitle">智慧养殖，科技兴农</p>
          <el-form ref="formRef" :model="form" :rules="rules" size="large" @keyup.enter="handleLogin">
            <el-form-item prop="username">
              <el-input v-model="form.username" placeholder="请输入用户名" prefix-icon="User" />
            </el-form-item>
            <el-form-item prop="password">
              <el-input v-model="form.password" type="password" placeholder="请输入密码" prefix-icon="Lock" show-password />
            </el-form-item>
            <el-form-item>
              <el-button type="primary" :loading="loading" class="login-btn" @click="handleLogin">
                {{ loading ? '登录中...' : '登 录' }}
              </el-button>
            </el-form-item>
          </el-form>
          <div class="demo-accounts">
            <p class="demo-title">示例账号</p>
            <div class="demo-list">
              <span class="demo-item" @click="fillAccount('admin', 'admin123')">管理员: admin</span>
              <span class="demo-item" @click="fillAccount('operator1', '123456')">操作员: operator1</span>
              <span class="demo-item" @click="fillAccount('viewer1', '123456')">观察员: viewer1</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUserStore } from '../stores/user'
import { login } from '../api'

const router = useRouter()
const userStore = useUserStore()
const formRef = ref(null)
const loading = ref(false)

const form = reactive({ username: '', password: '' })
const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const fillAccount = (username, password) => {
  form.username = username
  form.password = password
}

const handleLogin = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  loading.value = true
  try {
    const res = await login({ username: form.username, password: form.password })
    userStore.setToken(res.data.token)
    userStore.setUser(res.data.user)
    ElMessage.success('登录成功')
    router.push('/dashboard')
  } catch (e) {
    // error handled by interceptor
  } finally {
    loading.value = false
  }
}
</script>

<style lang="scss" scoped>
.login-page {
  width: 100vw;
  height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  overflow: hidden;
}

.login-bg {
  position: absolute;
  inset: 0;
  z-index: 0;
  .bg-image {
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: blur(2px);
  }
  .bg-overlay {
    position: absolute;
    inset: 0;
    background: linear-gradient(135deg, rgba(45, 138, 78, 0.85), rgba(27, 94, 32, 0.75));
  }
}

.login-container {
  position: relative;
  z-index: 1;
  display: flex;
  width: 900px;
  min-height: 520px;
  background: rgba(255, 255, 255, 0.95);
  border-radius: 20px;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
  overflow: hidden;
  backdrop-filter: blur(10px);
}

.login-left {
  flex: 1;
  background: linear-gradient(160deg, #2d8a4e, #1b5e20);
  padding: 48px 36px;
  display: flex;
  align-items: center;
  color: white;

  .brand-icon {
    font-size: 48px;
    margin-bottom: 16px;
  }

  h1 {
    font-size: 22px;
    font-weight: 700;
    margin-bottom: 8px;
    line-height: 1.4;
  }

  .brand-desc {
    font-size: 14px;
    opacity: 0.85;
    margin-bottom: 32px;
  }

  .feature-list {
    display: flex;
    flex-direction: column;
    gap: 16px;
  }

  .feature-item {
    display: flex;
    align-items: center;
    gap: 10px;
    font-size: 14px;
    opacity: 0.9;
    
    .el-icon {
      font-size: 18px;
      background: rgba(255,255,255,0.15);
      padding: 6px;
      border-radius: 8px;
    }
  }
}

.login-right {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px 40px;
}

.login-form-wrapper {
  width: 100%;
  max-width: 320px;

  h2 {
    font-size: 24px;
    color: #2c3e2d;
    margin-bottom: 4px;
  }

  .login-subtitle {
    color: #7a8e7b;
    font-size: 14px;
    margin-bottom: 32px;
  }

  .login-btn {
    width: 100%;
    height: 44px;
    font-size: 16px;
    border-radius: 10px;
    background: linear-gradient(135deg, #2d8a4e, #43a047);
    border: none;
    letter-spacing: 4px;
    
    &:hover {
      background: linear-gradient(135deg, #43a047, #66bb6a);
    }
  }
}

.demo-accounts {
  margin-top: 24px;
  padding-top: 20px;
  border-top: 1px dashed #d4e5d4;

  .demo-title {
    font-size: 12px;
    color: #7a8e7b;
    margin-bottom: 8px;
  }

  .demo-list {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .demo-item {
    font-size: 12px;
    color: #2d8a4e;
    background: #e8f5e9;
    padding: 4px 10px;
    border-radius: 6px;
    cursor: pointer;
    transition: all 0.2s;

    &:hover {
      background: #c8e6c9;
    }
  }
}
</style>

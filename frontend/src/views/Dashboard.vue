<template>
  <div class="dashboard-page">
    <!-- 页面标题 -->
    <div class="page-header">
      <div class="header-left">
        <h2>🐔 养殖场数据总览</h2>
        <p class="header-desc">基于YOLOv8深度学习的鸡只行为智能监测平台</p>
      </div>
      <div class="header-right">
        <el-button :icon="Refresh" circle @click="refreshAll" :loading="loading" />
        <span class="update-time">更新于 {{ updateTime }}</span>
      </div>
    </div>

    <!-- 统计卡片 -->
    <el-row :gutter="16" class="stat-cards">
      <el-col :span="4" v-for="card in statCards" :key="card.key">
        <div class="stat-card" :class="card.theme">
          <div class="stat-icon">{{ card.icon }}</div>
          <div class="stat-info">
            <div class="stat-value">{{ card.value }}</div>
            <div class="stat-label">{{ card.label }}</div>
          </div>
          <div class="stat-badge" v-if="card.badge">{{ card.badge }}</div>
        </div>
      </el-col>
    </el-row>

    <!-- 图表行 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :span="12">
        <div class="chart-card">
          <div class="card-title">🐔 行为分布统计</div>
          <v-chart class="chart" :option="pieOption" autoresize />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card">
          <div class="card-title">📊 置信度统计</div>
          <v-chart class="chart" :option="barOption" autoresize />
        </div>
      </el-col>
    </el-row>

    <!-- 表格行 -->
    <el-row :gutter="16" class="table-row">
      <el-col :span="12">
        <div class="table-card">
          <div class="card-title">🔔 最近告警</div>
          <el-table :data="recentAlerts" stripe size="small" max-height="320">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="title" label="告警内容" min-width="140" show-overflow-tooltip />
            <el-table-column prop="severity_name" label="级别" width="80">
              <template #default="{ row }">
                <el-tag :type="severityType(row.severity)" size="small">{{ row.severity_name }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="150" />
            <el-table-column prop="handled" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.handled ? 'success' : 'danger'" size="small">
                  {{ row.handled ? '已处理' : '未处理' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="table-card">
          <div class="card-title">📋 最近任务</div>
          <el-table :data="recentTasks" stripe size="small" max-height="320">
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column prop="video_name" label="视频" min-width="120" show-overflow-tooltip />
            <el-table-column prop="model_version" label="模型" width="90" />
            <el-table-column prop="status" label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="statusType(row.status)" size="small">{{ statusLabel(row.status) }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="progress" label="进度" width="80">
              <template #default="{ row }">
                <el-progress :percentage="row.progress || 0" :stroke-width="6" :show-text="false"
                  :color="row.status === 'failed' ? '#e74c3c' : '#2d8a4e'" />
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="150" />
          </el-table>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import {
  getDashboardStats,
  getBehaviorDistribution,
  getRecentAlerts,
  getRecentTasks,
  getConfidenceStats
} from '../api'

use([CanvasRenderer, PieChart, BarChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const COLORS = ['#2d8a4e', '#43a047', '#66bb6a', '#ef9a3d', '#e74c3c']

const loading = ref(false)
const updateTime = ref('')
const stats = ref({})
const behaviorData = ref([])
const confidenceData = ref([])
const recentAlerts = ref([])
const recentTasks = ref([])

// 统计卡片
const statCards = computed(() => [
  { key: 'video', icon: '🎬', label: '视频总数', value: stats.value.video_count ?? '-', theme: 'green' },
  { key: 'task', icon: '⚙️', label: '检测任务', value: stats.value.task_count ?? '-', theme: 'green' },
  { key: 'result', icon: '📊', label: '检测结果', value: stats.value.result_count ?? '-', theme: 'green' },
  { key: 'alert', icon: '🔔', label: '告警总数', value: stats.value.alert_count ?? '-', theme: 'orange', badge: stats.value.unread_alerts ? `${stats.value.unread_alerts}未读` : null },
  { key: 'camera', icon: '📷', label: '在线摄像头', value: `${stats.value.camera_online ?? 0}/${stats.value.camera_total ?? 0}`, theme: 'green' },
  { key: 'abnormal', icon: '⚠️', label: '异常行为', value: stats.value.abnormal_count ?? '-', theme: 'red', badge: stats.value.unhandled_alerts ? `${stats.value.unhandled_alerts}待处理` : null }
])

// 饼图配置
const pieOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  legend: { bottom: 0, textStyle: { color: '#555' } },
  color: COLORS,
  series: [{
    type: 'pie',
    radius: ['40%', '65%'],
    center: ['50%', '45%'],
    avoidLabelOverlap: true,
    itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
    label: { show: true, formatter: '{b}\n{d}%', fontSize: 12 },
    emphasis: {
      label: { show: true, fontSize: 14, fontWeight: 'bold' },
      itemStyle: { shadowBlur: 10, shadowOffsetX: 0, shadowColor: 'rgba(0,0,0,0.2)' }
    },
    data: behaviorData.value
  }]
}))

// 柱状图配置
const barOption = computed(() => {
  const categories = confidenceData.value.map(d => d.behavior)
  return {
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, textStyle: { color: '#555' } },
    grid: { left: 50, right: 20, top: 20, bottom: 40 },
    xAxis: { type: 'category', data: categories, axisLabel: { fontSize: 11 } },
    yAxis: { type: 'value', max: 1, axisLabel: { formatter: v => (v * 100).toFixed(0) + '%' } },
    color: COLORS,
    series: [
      { name: '平均值', type: 'bar', data: confidenceData.value.map(d => d.avg), barGap: '10%' },
      { name: '最小值', type: 'bar', data: confidenceData.value.map(d => d.min) },
      { name: '最大值', type: 'bar', data: confidenceData.value.map(d => d.max) }
    ]
  }
})

// 状态映射
const statusMap = { pending: '待处理', running: '检测中', completed: '已完成', failed: '失败' }
const statusTypeMap = { pending: 'info', running: 'warning', completed: 'success', failed: 'danger' }
const statusLabel = (s) => statusMap[s] || s
const statusType = (s) => statusTypeMap[s] || 'info'

// 告警级别
const severityType = (s) => {
  const map = { critical: 'danger', high: 'warning', medium: 'warning', low: 'success' }
  return map[s] || 'info'
}

// 数据加载
const fetchAll = async () => {
  loading.value = true
  try {
    const [s, b, a, t, c] = await Promise.all([
      getDashboardStats(),
      getBehaviorDistribution(),
      getRecentAlerts(),
      getRecentTasks(),
      getConfidenceStats()
    ])
    stats.value = s.data || {}
    behaviorData.value = b.data || []
    recentAlerts.value = a.data || []
    recentTasks.value = t.data || []
    confidenceData.value = c.data || []
    updateTime.value = new Date().toLocaleString('zh-CN')
  } catch (e) {
    console.error('Dashboard fetch error:', e)
  } finally {
    loading.value = false
  }
}

const refreshAll = () => fetchAll()

onMounted(() => fetchAll())
</script>

<style lang="scss" scoped>
.dashboard-page {
  padding: 20px;
  background: #f5f8f5;
  min-height: 100%;
}

/* 页面标题 */
.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;

  h2 {
    font-size: 22px;
    color: #2c3e2d;
    margin: 0;
  }

  .header-desc {
    font-size: 13px;
    color: #7a8e7b;
    margin: 4px 0 0;
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 10px;

    .update-time {
      font-size: 12px;
      color: #999;
    }
  }
}

/* 统计卡片 */
.stat-cards {
  margin-bottom: 16px;
}

.stat-card {
  background: #fff;
  border-radius: 12px;
  padding: 18px 16px;
  display: flex;
  align-items: center;
  gap: 14px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
  transition: transform 0.2s, box-shadow 0.2s;
  border-left: 4px solid #2d8a4e;
  position: relative;
  overflow: hidden;

  &:hover {
    transform: translateY(-2px);
    box-shadow: 0 6px 20px rgba(45, 138, 78, 0.12);
  }

  &.orange {
    border-left-color: #ef9a3d;
  }

  &.red {
    border-left-color: #e74c3c;
  }

  .stat-icon {
    font-size: 32px;
    line-height: 1;
  }

  .stat-info {
    flex: 1;
    min-width: 0;
  }

  .stat-value {
    font-size: 24px;
    font-weight: 700;
    color: #2c3e2d;
    line-height: 1.2;
  }

  .stat-label {
    font-size: 12px;
    color: #7a8e7b;
    margin-top: 2px;
  }

  .stat-badge {
    position: absolute;
    top: 8px;
    right: 8px;
    background: #e74c3c;
    color: #fff;
    font-size: 10px;
    padding: 2px 6px;
    border-radius: 8px;
    line-height: 1.4;
    white-space: nowrap;
  }
}

/* 图表卡片 */
.chart-row {
  margin-bottom: 16px;
}

.chart-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);

  .chart {
    width: 100%;
    height: 320px;
  }
}

/* 表格卡片 */
.table-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
}

.card-title {
  font-size: 15px;
  font-weight: 600;
  color: #2c3e2d;
  margin-bottom: 14px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e8f5e9;
}

/* Element Plus 覆盖 */
:deep(.el-table) {
  --el-table-border-color: #e8f5e9;
  --el-table-header-bg-color: #f0f8f0;

  th {
    font-weight: 600;
    color: #2c3e2d;
  }
}

:deep(.el-progress-bar__outer) {
  background-color: #e8f5e9;
}

:deep(.el-tag--success) {
  --el-tag-bg-color: #e8f5e9;
  --el-tag-text-color: #2d8a4e;
  --el-tag-border-color: #c8e6c9;
}

:deep(.el-tag--danger) {
  --el-tag-bg-color: #fdecea;
  --el-tag-text-color: #e74c3c;
  --el-tag-border-color: #f5c6cb;
}

:deep(.el-tag--warning) {
  --el-tag-bg-color: #fef3e2;
  --el-tag-text-color: #ef9a3d;
  --el-tag-border-color: #fde2b5;
}
</style>

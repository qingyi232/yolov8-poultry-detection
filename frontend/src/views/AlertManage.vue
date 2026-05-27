<template>
  <div class="page-card">
    <div class="page-header">
      <h2 class="page-title">告警管理</h2>
      <el-button type="primary" @click="handleBatchRead">全部已读</el-button>
    </div>

    <div class="stats-row">
      <div class="stat-card" v-for="s in statCards" :key="s.label">
        <div class="stat-value">{{ s.value }}</div>
        <div class="stat-label">{{ s.label }}</div>
      </div>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.severity" placeholder="严重程度" clearable style="width: 140px" @change="fetchData">
        <el-option label="全部" value="" />
        <el-option label="紧急" value="critical" />
        <el-option label="高" value="high" />
        <el-option label="中" value="medium" />
        <el-option label="低" value="low" />
      </el-select>
      <el-select v-model="filters.alert_type" placeholder="告警类型" clearable style="width: 140px" @change="fetchData">
        <el-option label="全部" value="" />
        <el-option label="异常行为" value="abnormal_behavior" />
        <el-option label="健康预警" value="health_warning" />
        <el-option label="死亡检测" value="death_detection" />
      </el-select>
      <el-select v-model="filters.handled" placeholder="处理状态" clearable style="width: 140px" @change="fetchData">
        <el-option label="全部" value="" />
        <el-option label="已处理" :value="true" />
        <el-option label="未处理" :value="false" />
      </el-select>
    </div>

    <el-table :data="tableData" stripe border style="width: 100%">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="title" label="标题" min-width="160" show-overflow-tooltip />
      <el-table-column label="告警类型" width="110">
        <template #default="{ row }">{{ alertTypeName[row.alert_type] || row.alert_type }}</template>
      </el-table-column>
      <el-table-column label="严重程度" width="100">
        <template #default="{ row }">
          <el-tag :type="severityTag[row.severity]" effect="dark">{{ severityName[row.severity] || row.severity }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="置信度" width="100">
        <template #default="{ row }">{{ row.confidence ? (row.confidence * 100).toFixed(1) + '%' : '-' }}</template>
      </el-table-column>
      <el-table-column label="已读" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_read ? 'success' : 'info'" size="small">{{ row.is_read ? '是' : '否' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="已处理" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.handled ? 'success' : 'info'" size="small">{{ row.handled ? '是' : '否' }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="创建时间" width="170" />
      <el-table-column label="操作" width="160" fixed="right">
        <template #default="{ row }">
          <el-button v-if="!row.is_read" type="primary" link size="small" @click="onMarkRead(row)">标记已读</el-button>
          <el-button v-if="!row.handled" type="warning" link size="small" @click="onHandle(row)">处理</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="size"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        background
        @current-change="fetchData"
        @size-change="fetchData"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAlerts, markAlertRead, handleAlert, batchReadAlerts, getAlertStats } from '../api'

const severityTag = { critical: 'danger', high: 'warning', medium: 'warning', low: 'success' }
const severityName = { critical: '紧急', high: '高', medium: '中', low: '低' }
const alertTypeName = { abnormal_behavior: '异常行为', health_warning: '健康预警', death_detection: '死亡检测' }

const filters = reactive({ severity: '', alert_type: '', handled: '' })
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const stats = ref({ total: 0, unread: 0, unhandled: 0, urgent: 0 })

const statCards = computed(() => [
  { label: '总告警', value: stats.value.total },
  { label: '未读告警', value: stats.value.unread },
  { label: '未处理', value: stats.value.unhandled },
  { label: '紧急告警', value: stats.value.urgent }
])

const fetchData = async () => {
  try {
    const params = { page: page.value, size: size.value }
    if (filters.severity) params.severity = filters.severity
    if (filters.alert_type) params.alert_type = filters.alert_type
    if (filters.handled !== '') params.handled = filters.handled
    const res = await getAlerts(params)
    tableData.value = res.data.list
    total.value = res.data.total
  } catch (e) {}
}

const fetchStats = async () => {
  try {
    const res = await getAlertStats()
    const d = res.data
    stats.value.total = d.total || 0
    stats.value.unread = d.unread || 0
    stats.value.unhandled = d.unhandled || 0
    const critical = (d.by_severity || []).find(i => i.severity === 'critical')
    stats.value.urgent = critical ? critical.count : 0
  } catch (e) {}
}

const onMarkRead = async (row) => {
  try {
    await markAlertRead(row.id)
    row.is_read = true
    ElMessage.success('已标记为已读')
    fetchStats()
  } catch (e) {}
}

const onHandle = async (row) => {
  try {
    await handleAlert(row.id)
    row.handled = true
    ElMessage.success('已处理')
    fetchStats()
  } catch (e) {}
}

const handleBatchRead = async () => {
  try {
    await batchReadAlerts()
    ElMessage.success('全部标记为已读')
    fetchData()
    fetchStats()
  } catch (e) {}
}

onMounted(() => {
  fetchStats()
  fetchData()
})
</script>

<style lang="scss" scoped>
.page-card {
  background: #fff;
  border-radius: 12px;
  padding: 24px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 20px;

  .page-title {
    font-size: 20px;
    font-weight: 600;
    color: #2c3e2d;
    position: relative;
    padding-left: 12px;

    &::before {
      content: '';
      position: absolute;
      left: 0;
      top: 50%;
      transform: translateY(-50%);
      width: 4px;
      height: 20px;
      background: #2d8a4e;
      border-radius: 2px;
    }
  }

  .el-button--primary {
    background: #2d8a4e;
    border-color: #2d8a4e;
    &:hover { background: #43a047; border-color: #43a047; }
  }
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-bottom: 20px;
}

.stat-card {
  background: linear-gradient(135deg, #e8f5e9, #f1f8e9);
  border-radius: 10px;
  padding: 18px 20px;
  text-align: center;
  border: 1px solid #c8e6c9;

  .stat-value {
    font-size: 28px;
    font-weight: 700;
    color: #2d8a4e;
  }

  .stat-label {
    font-size: 13px;
    color: #6b8e6b;
    margin-top: 4px;
  }
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 18px;
  flex-wrap: wrap;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}
</style>

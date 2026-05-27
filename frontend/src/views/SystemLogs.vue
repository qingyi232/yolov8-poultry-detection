<template>
  <div class="page-card">
    <div class="page-header">
      <h2 class="page-title">📝 系统日志</h2>
      <div class="header-actions">
        <el-select v-model="filterModule" placeholder="全部模块" clearable style="width: 180px" @change="loadLogs">
          <el-option label="全部" value="" />
          <el-option label="认证模块" value="认证模块" />
          <el-option label="视频管理" value="视频管理" />
          <el-option label="检测管理" value="检测管理" />
          <el-option label="告警管理" value="告警管理" />
          <el-option label="系统管理" value="系统管理" />
          <el-option label="数据看板" value="数据看板" />
        </el-select>
      </div>
    </div>

    <el-table :data="logs" stripe v-loading="loading">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column label="用户" width="140">
        <template #default="{ row }">
          <span>{{ row.real_name || row.username }}</span>
          <span v-if="row.real_name" class="sub-text"> ({{ row.username }})</span>
        </template>
      </el-table-column>
      <el-table-column prop="action" label="操作" width="140" />
      <el-table-column prop="module" label="模块" width="120">
        <template #default="{ row }">
          <el-tag effect="plain" size="small">{{ row.module }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="detail" label="详情" min-width="200" show-overflow-tooltip />
      <el-table-column prop="ip_address" label="IP地址" width="140" />
      <el-table-column prop="created_at" label="时间" width="170" />
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadLogs"
        @current-change="loadLogs"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSystemLogs } from '../api'

const logs = ref([])
const loading = ref(false)
const filterModule = ref('')
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)

const loadLogs = async () => {
  loading.value = true
  try {
    const params = { page: page.value, size: pageSize.value }
    if (filterModule.value) params.module = filterModule.value
    const res = await getSystemLogs(params)
    logs.value = res.data?.list || []
    total.value = res.data?.total || 0
  } catch {
    ElMessage.error('加载日志失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadLogs)
</script>

<style lang="scss" scoped>
.page-card {
  padding: 20px;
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
    margin: 0;
  }
}

.sub-text {
  color: #999;
  font-size: 12px;
}

:deep(.el-table) {
  --el-table-header-bg-color: #f1f8f2;
  --el-table-header-text-color: #2c3e2d;
  --el-table-row-hover-bg-color: #e8f5e9;
  border-radius: 8px;
  overflow: hidden;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid #f0f7f0;
}
</style>

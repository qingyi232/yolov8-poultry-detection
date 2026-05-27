<template>
  <div class="page-card">
    <div class="page-header">
      <span class="page-title">行为检测</span>
      <el-button type="primary" @click="createDialogVisible = true">新建任务</el-button>
    </div>

    <el-table :data="taskList" v-loading="loading" stripe>
      <el-table-column prop="id" label="任务ID" width="100" />
      <el-table-column prop="video_name" label="关联视频" min-width="160" show-overflow-tooltip />
      <el-table-column prop="model_version" label="模型版本" width="120" />
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status).type" size="small">
            {{ statusTag(row.status).label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="进度" width="180">
        <template #default="{ row }">
          <el-progress
            :percentage="row.progress || 0"
            :status="progressStatus(row.status)"
            :stroke-width="14"
            :text-inside="true"
          />
        </template>
      </el-table-column>
      <el-table-column prop="start_time" label="开始时间" width="180" />
      <el-table-column prop="end_time" label="结束时间" width="180" />
      <el-table-column prop="creator_name" label="创建人" width="100" />
      <el-table-column label="操作" width="120" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.status === 'failed'"
            type="primary"
            size="small"
            link
            @click="handleRestart(row.id)"
          >重新检测</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination-wrap">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="size"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="fetchTasks"
        @current-change="fetchTasks"
      />
    </div>

    <!-- 新建任务对话框 -->
    <el-dialog v-model="createDialogVisible" title="新建检测任务" width="480px" destroy-on-close>
      <el-form :model="taskForm" label-width="90px">
        <el-form-item label="选择视频">
          <el-select v-model="taskForm.video_id" placeholder="请选择视频" filterable style="width: 100%">
            <el-option
              v-for="v in videoOptions"
              :key="v.id"
              :label="v.original_name"
              :value="v.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="模型版本">
          <el-select v-model="taskForm.model_version" placeholder="请选择模型" style="width: 100%">
            <el-option label="YOLOv8n (轻量)" value="yolov8n" />
            <el-option label="YOLOv8s (标准)" value="yolov8s" />
            <el-option label="YOLOv8m (中等)" value="yolov8m" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getTasks, createTask, getVideos } from '../api'
import request from '../utils/request'

const taskList = ref([])
const loading = ref(false)
const page = ref(1)
const size = ref(10)
const total = ref(0)

const createDialogVisible = ref(false)
const creating = ref(false)
const videoOptions = ref([])
const taskForm = ref({
  video_id: '',
  model_version: ''
})

const statusMap = {
  pending:   { type: 'info',    label: '待处理' },
  running:   { type: 'warning', label: '检测中' },
  completed: { type: 'success', label: '已完成' },
  failed:    { type: 'danger',  label: '失败' }
}

const statusTag = (status) => statusMap[status] || { type: 'info', label: status }

const progressStatus = (status) => {
  if (status === 'completed') return 'success'
  if (status === 'failed') return 'exception'
  return ''
}

const fetchTasks = async () => {
  loading.value = true
  try {
    const res = await getTasks({ page: page.value, size: size.value })
    taskList.value = res.data.list
    total.value = res.data.total
  } catch {
    ElMessage.error('获取任务列表失败')
  } finally {
    loading.value = false
  }
}

const fetchVideoOptions = async () => {
  try {
    const res = await getVideos({ page: 1, size: 100 })
    videoOptions.value = res.data.list
  } catch {
    ElMessage.error('获取视频列表失败')
  }
}

const handleCreate = async () => {
  if (!taskForm.value.video_id) {
    ElMessage.warning('请选择视频')
    return
  }
  if (!taskForm.value.model_version) {
    ElMessage.warning('请选择模型版本')
    return
  }
  creating.value = true
  try {
    await createTask({
      video_id: taskForm.value.video_id,
      model_version: taskForm.value.model_version
    })
    ElMessage.success('任务创建成功')
    createDialogVisible.value = false
    taskForm.value = { video_id: '', model_version: '' }
    fetchTasks()
    startAutoRefresh()
  } catch {
    ElMessage.error('任务创建失败')
  } finally {
    creating.value = false
  }
}

const handleRestart = async (taskId) => {
  try {
    await request.post(`/detection/tasks/${taskId}/restart`)
    ElMessage.success('任务已重新启动')
    fetchTasks()
    startAutoRefresh()
  } catch {
    ElMessage.error('重新启动失败')
  }
}

// 自动刷新：有running任务时每5秒刷新一次
let refreshTimer = null
const startAutoRefresh = () => {
  if (refreshTimer) return
  refreshTimer = setInterval(() => {
    const hasRunning = taskList.value.some(t => t.status === 'running' || t.status === 'pending')
    if (hasRunning) {
      fetchTasks()
    } else {
      clearInterval(refreshTimer)
      refreshTimer = null
    }
  }, 5000)
}

onMounted(() => {
  fetchTasks().then(() => {
    const hasRunning = taskList.value.some(t => t.status === 'running' || t.status === 'pending')
    if (hasRunning) startAutoRefresh()
  })
  fetchVideoOptions()
})

onUnmounted(() => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
})
</script>

<style lang="scss" scoped>
$primary: #2d8a4e;

.page-card {
  background: #fff;
  border-radius: 8px;
  padding: 24px;
  min-height: calc(100vh - 120px);
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;

  .page-title {
    font-size: 20px;
    font-weight: 600;
    color: #303133;
  }

  .el-button--primary {
    background-color: $primary;
    border-color: $primary;

    &:hover {
      background-color: lighten($primary, 8%);
      border-color: lighten($primary, 8%);
    }
  }
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}

:deep(.el-table) {
  th.el-table__cell {
    background-color: #f5f7fa;
    color: #606266;
  }
}

:deep(.el-progress-bar__inner) {
  background-color: $primary;
}
</style>

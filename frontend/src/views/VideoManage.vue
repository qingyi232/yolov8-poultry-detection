<template>
  <div class="page-card">
    <div class="page-header">
      <span class="page-title">视频管理</span>
      <el-button type="primary" @click="uploadDialogVisible = true">上传视频</el-button>
    </div>

    <div class="filter-bar">
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable @change="handleFilter">
        <el-option label="全部" value="" />
        <el-option label="待处理" value="pending" />
        <el-option label="处理中" value="processing" />
        <el-option label="已完成" value="completed" />
        <el-option label="失败" value="failed" />
      </el-select>
    </div>

    <el-table :data="videoList" v-loading="loading" stripe>
      <el-table-column prop="original_name" label="视频名称" min-width="180" show-overflow-tooltip />
      <el-table-column prop="resolution" label="分辨率" width="120" />
      <el-table-column label="时长" width="100">
        <template #default="{ row }">{{ formatDuration(row.duration) }}</template>
      </el-table-column>
      <el-table-column label="文件大小" width="120">
        <template #default="{ row }">{{ formatSize(row.file_size) }}</template>
      </el-table-column>
      <el-table-column label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTag(row.status).type" size="small">
            {{ statusTag(row.status).label }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="上传时间" width="180" />
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button type="danger" link size="small" @click="handleDelete(row)">删除</el-button>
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
        @size-change="fetchVideos"
        @current-change="fetchVideos"
      />
    </div>

    <!-- 上传对话框 -->
    <el-dialog v-model="uploadDialogVisible" title="上传视频" width="500px" destroy-on-close>
      <el-upload
        ref="uploadRef"
        drag
        action=""
        :auto-upload="false"
        :limit="1"
        accept="video/*"
        :on-exceed="() => ElMessage.warning('只能上传一个视频文件')"
        :on-change="handleFileChange"
      >
        <el-icon class="el-icon--upload"><UploadFilled /></el-icon>
        <div class="el-upload__text">将文件拖到此处，或<em>点击上传</em></div>
        <template #tip>
          <div class="el-upload__tip">支持 mp4 / avi / mov 格式视频文件</div>
        </template>
      </el-upload>
      <template #footer>
        <el-button @click="uploadDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="uploading" @click="handleUpload">确认上传</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { UploadFilled } from '@element-plus/icons-vue'
import { getVideos, uploadVideo, deleteVideo } from '../api'

const videoList = ref([])
const loading = ref(false)
const page = ref(1)
const size = ref(10)
const total = ref(0)
const filterStatus = ref('')

const uploadDialogVisible = ref(false)
const uploading = ref(false)
const uploadRef = ref(null)
const selectedFile = ref(null)

const statusMap = {
  pending:    { type: 'info',    label: '待处理' },
  processing: { type: 'warning', label: '处理中' },
  completed:  { type: 'success', label: '已完成' },
  failed:     { type: 'danger',  label: '失败' }
}

const statusTag = (status) => statusMap[status] || { type: 'info', label: status }

const formatDuration = (s) => {
  if (s == null) return '--'
  return Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0')
}

const formatSize = (bytes) => {
  if (bytes == null) return '--'
  return (bytes / 1024 / 1024).toFixed(2) + ' MB'
}

const fetchVideos = async () => {
  loading.value = true
  try {
    const params = { page: page.value, size: size.value }
    if (filterStatus.value) params.status = filterStatus.value
    const res = await getVideos(params)
    videoList.value = res.data.list
    total.value = res.data.total
  } catch {
    ElMessage.error('获取视频列表失败')
  } finally {
    loading.value = false
  }
}

const handleFilter = () => {
  page.value = 1
  fetchVideos()
}

const handleFileChange = (file) => {
  selectedFile.value = file.raw
}

const handleUpload = async () => {
  if (!selectedFile.value) {
    ElMessage.warning('请先选择视频文件')
    return
  }
  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', selectedFile.value)
    await uploadVideo(formData)
    ElMessage.success('上传成功')
    uploadDialogVisible.value = false
    selectedFile.value = null
    fetchVideos()
  } catch {
    ElMessage.error('上传失败')
  } finally {
    uploading.value = false
  }
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除视频「${row.original_name}」？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await deleteVideo(row.id)
      ElMessage.success('删除成功')
      fetchVideos()
    } catch {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}

onMounted(fetchVideos)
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

.filter-bar {
  margin-bottom: 16px;

  .el-select {
    width: 160px;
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
</style>

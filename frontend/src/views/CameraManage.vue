<template>
  <div class="page-card">
    <div class="page-header">
      <h2 class="page-title">📷 摄像头管理</h2>
      <el-button type="primary" @click="openDialog()">
        <el-icon><Plus /></el-icon> 添加摄像头
      </el-button>
    </div>

    <el-row :gutter="16">
      <el-col :span="6" v-for="cam in cameras" :key="cam.id">
        <div class="camera-card">
          <div class="camera-header">
            <span class="camera-name">{{ cam.name }}</span>
            <el-tag :type="cam.status === 'online' ? 'success' : 'danger'" size="small" effect="dark">
              {{ cam.status === 'online' ? '在线' : '离线' }}
            </el-tag>
          </div>
          <div class="camera-body">
            <div class="camera-info-item">
              <el-icon><Location /></el-icon>
              <span>{{ cam.location || '未设置' }}</span>
            </div>
            <div class="camera-info-item">
              <el-icon><VideoCameraFilled /></el-icon>
              <span>{{ cam.type?.toUpperCase() || 'RTSP' }}</span>
            </div>
            <div class="camera-info-item camera-url">
              <el-icon><Link /></el-icon>
              <span>{{ cam.url }}</span>
            </div>
          </div>
          <div class="camera-footer">
            <el-button text type="primary" size="small" @click="openDialog(cam)">编辑</el-button>
            <el-button text type="danger" size="small" @click="handleDelete(cam)">删除</el-button>
          </div>
        </div>
      </el-col>
    </el-row>

    <el-empty v-if="!cameras.length && !loading" description="暂无摄像头" />

    <!-- 添加/编辑对话框 -->
    <el-dialog v-model="dialogVisible" :title="isEdit ? '编辑摄像头' : '添加摄像头'" width="480px" destroy-on-close>
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入摄像头名称" />
        </el-form-item>
        <el-form-item label="地址" prop="url">
          <el-input v-model="form.url" placeholder="rtsp://... 或 http://..." />
        </el-form-item>
        <el-form-item label="位置" prop="location">
          <el-input v-model="form.location" placeholder="如：1号鸡舍" />
        </el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="form.type" placeholder="选择类型" style="width: 100%">
            <el-option label="RTSP" value="rtsp" />
            <el-option label="HTTP" value="http" />
            <el-option label="文件" value="file" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Plus, Location, VideoCameraFilled, Link } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getCameras, createCamera, updateCamera, deleteCamera } from '../api'

const cameras = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const submitting = ref(false)
const isEdit = ref(false)
const editId = ref(null)
const formRef = ref(null)

const form = reactive({ name: '', url: '', location: '', type: 'rtsp' })
const rules = {
  name: [{ required: true, message: '请输入名称', trigger: 'blur' }],
  url: [{ required: true, message: '请输入地址', trigger: 'blur' }]
}

const loadCameras = async () => {
  loading.value = true
  try {
    const res = await getCameras()
    cameras.value = res.data || []
  } catch {
    ElMessage.error('加载摄像头列表失败')
  } finally {
    loading.value = false
  }
}

const openDialog = (cam) => {
  if (cam) {
    isEdit.value = true
    editId.value = cam.id
    Object.assign(form, { name: cam.name, url: cam.url, location: cam.location || '', type: cam.type || 'rtsp' })
  } else {
    isEdit.value = false
    editId.value = null
    Object.assign(form, { name: '', url: '', location: '', type: 'rtsp' })
  }
  dialogVisible.value = true
}

const handleSubmit = async () => {
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return
  submitting.value = true
  try {
    if (isEdit.value) {
      await updateCamera(editId.value, { ...form })
      ElMessage.success('更新成功')
    } else {
      await createCamera({ ...form })
      ElMessage.success('添加成功')
    }
    dialogVisible.value = false
    loadCameras()
  } catch {
    ElMessage.error('操作失败')
  } finally {
    submitting.value = false
  }
}

const handleDelete = (cam) => {
  ElMessageBox.confirm(`确定删除摄像头「${cam.name}」？`, '删除确认', {
    type: 'warning',
    confirmButtonText: '删除',
    cancelButtonText: '取消'
  }).then(async () => {
    await deleteCamera(cam.id)
    ElMessage.success('删除成功')
    loadCameras()
  }).catch(() => {})
}

onMounted(loadCameras)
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

  .el-button--primary {
    background: #2d8a4e;
    border-color: #2d8a4e;
    &:hover { background: #43a047; border-color: #43a047; }
  }
}

.camera-card {
  background: #fff;
  border-radius: 12px;
  border: 1px solid #e8f5e9;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
  margin-bottom: 16px;
  transition: box-shadow 0.2s;

  &:hover {
    box-shadow: 0 4px 20px rgba(45, 138, 78, 0.12);
  }

  .camera-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 16px 16px 0;

    .camera-name {
      font-size: 15px;
      font-weight: 600;
      color: #2c3e2d;
    }
  }

  .camera-body {
    padding: 12px 16px;

    .camera-info-item {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 13px;
      color: #5a6b5a;
      margin-bottom: 6px;

      .el-icon { color: #2d8a4e; font-size: 14px; }
    }

    .camera-url {
      span {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
        max-width: 180px;
        display: inline-block;
      }
    }
  }

  .camera-footer {
    padding: 8px 16px 12px;
    border-top: 1px solid #f0f7f0;
    display: flex;
    justify-content: flex-end;
    gap: 4px;
  }
}

:deep(.el-dialog) {
  border-radius: 12px;
}
</style>

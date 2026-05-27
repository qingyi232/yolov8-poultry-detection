<template>
  <div class="page-card">
    <div class="page-header">
      <h2 class="page-title">检测结果</h2>
    </div>

    <div class="filter-bar">
      <el-select v-model="filters.task_id" placeholder="选择任务" clearable style="width: 200px" @change="fetchData">
        <el-option v-for="t in taskList" :key="t.id" :label="`任务 #${t.id}`" :value="t.id" />
      </el-select>
      <el-select v-model="filters.behavior" placeholder="行为类型" clearable style="width: 140px" @change="fetchData">
        <el-option label="全部" value="" />
        <el-option label="直立" value="standing" />
        <el-option label="采食" value="eating" />
        <el-option label="饮水" value="drinking" />
        <el-option label="跛行" value="limping" />
        <el-option label="蜷缩" value="crouching" />
      </el-select>
    </div>

    <el-table :data="tableData" stripe border style="width: 100%">
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="task_id" label="任务ID" width="80" />
      <el-table-column prop="frame_number" label="帧号" width="80" />
      <el-table-column prop="timestamp" label="时间戳" width="110">
        <template #default="{ row }">{{ row.timestamp ? Number(row.timestamp).toFixed(2) + 's' : '-' }}</template>
      </el-table-column>
      <el-table-column label="行为类型" width="110">
        <template #default="{ row }">
          <el-tag :color="behaviorColor[row.behavior_type]" effect="dark" style="border: none; color: #fff">
            {{ row.behavior_name || behaviorName[row.behavior_type] || row.behavior_type }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="置信度" width="160">
        <template #default="{ row }">
          <el-progress :percentage="Math.round(row.confidence * 100)" :stroke-width="14" :color="behaviorColor[row.behavior_type] || '#2d8a4e'" />
        </template>
      </el-table-column>
      <el-table-column label="边界框坐标" min-width="180">
        <template #default="{ row }">
          <span class="bbox-text">x:{{ row.bbox_x }} y:{{ row.bbox_y }} w:{{ row.bbox_w }} h:{{ row.bbox_h }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="created_at" label="检测时间" width="170" />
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
import { ref, reactive, onMounted } from 'vue'
import { getResults, getTasks } from '../api'

const behaviorColor = {
  standing: '#2d8a4e',
  eating: '#43a047',
  drinking: '#5a9e8f',
  limping: '#ef9a3d',
  crouching: '#e74c3c'
}
const behaviorName = {
  standing: '直立',
  eating: '采食',
  drinking: '饮水',
  limping: '跛行',
  crouching: '蜷缩'
}

const filters = reactive({ task_id: '', behavior: '' })
const tableData = ref([])
const total = ref(0)
const page = ref(1)
const size = ref(10)
const taskList = ref([])

const fetchData = async () => {
  try {
    const params = { page: page.value, size: size.value }
    if (filters.task_id) params.task_id = filters.task_id
    if (filters.behavior) params.behavior = filters.behavior
    const res = await getResults(params)
    tableData.value = res.data.list
    total.value = res.data.total
  } catch (e) {}
}

const fetchTasks = async () => {
  try {
    const res = await getTasks({ page: 1, size: 100 })
    taskList.value = res.data.list
  } catch (e) {}
}

onMounted(() => {
  fetchTasks()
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
}

.filter-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 18px;
  flex-wrap: wrap;
}

.bbox-text {
  font-family: 'Courier New', monospace;
  font-size: 13px;
  color: #666;
}

.pagination-wrap {
  display: flex;
  justify-content: flex-end;
  margin-top: 18px;
}

:deep(.el-progress__text) {
  font-size: 12px !important;
}
</style>

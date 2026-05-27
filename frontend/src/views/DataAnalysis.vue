<template>
  <div class="page-card">
    <div class="page-header">
      <h2 class="page-title">📊 数据分析</h2>
      <el-button :icon="Refresh" circle @click="loadAll" :loading="loading" />
    </div>

    <!-- 图表区域 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :span="12">
        <div class="chart-card">
          <div class="card-title">🐔 行为分布</div>
          <v-chart class="chart" :option="pieOption" autoresize />
        </div>
      </el-col>
      <el-col :span="12">
        <div class="chart-card">
          <div class="card-title">📈 置信度统计</div>
          <v-chart class="chart" :option="confidenceBarOption" autoresize />
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="16" class="chart-row">
      <el-col :span="24">
        <div class="chart-card">
          <div class="card-title">📉 行为趋势（按任务）</div>
          <v-chart class="chart chart-wide" :option="trendOption" autoresize />
        </div>
      </el-col>
    </el-row>

    <!-- 统计表格 -->
    <div class="table-card">
      <div class="card-title">📋 行为统计明细</div>
      <el-table :data="tableData" stripe>
        <el-table-column prop="behavior_name" label="行为名称" min-width="120" />
        <el-table-column prop="count" label="检测次数" width="120" sortable />
        <el-table-column prop="avg_confidence" label="平均置信度" width="140">
          <template #default="{ row }">
            <el-progress :percentage="Math.round(row.avg_confidence * 100)" :stroke-width="8"
              :color="row.avg_confidence >= 0.8 ? '#2d8a4e' : row.avg_confidence >= 0.6 ? '#ef9a3d' : '#e74c3c'" />
          </template>
        </el-table-column>
        <el-table-column prop="percentage" label="占比" width="120">
          <template #default="{ row }">
            <el-tag type="success" effect="plain">{{ row.percentage }}%</el-tag>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { Refresh } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart, LineChart } from 'echarts/charts'
import { TitleComponent, TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { getBehaviorDistribution, getStatistics, getTrend, getConfidenceStats } from '../api'

use([CanvasRenderer, PieChart, BarChart, LineChart, TitleComponent, TooltipComponent, LegendComponent, GridComponent])

const COLORS = ['#2d8a4e', '#43a047', '#66bb6a', '#ef9a3d', '#e74c3c']

const loading = ref(false)
const distributionData = ref([])
const tableData = ref([])
const trendData = ref({ task_ids: [], series: [] })
const confidenceData = ref([])

const pieOption = computed(() => ({
  tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
  legend: { bottom: 0, textStyle: { color: '#5a6b5a' } },
  color: COLORS,
  series: [{
    type: 'pie',
    radius: ['40%', '70%'],
    avoidLabelOverlap: true,
    itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
    label: { show: true, formatter: '{b}\n{d}%' },
    data: distributionData.value.map(d => ({ name: d.name, value: d.value }))
  }]
}))

const trendOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  legend: { bottom: 0, textStyle: { color: '#5a6b5a' } },
  grid: { left: 50, right: 20, top: 20, bottom: 50 },
  color: COLORS,
  xAxis: {
    type: 'category',
    data: trendData.value.task_ids,
    axisLabel: { color: '#5a6b5a' }
  },
  yAxis: { type: 'value', axisLabel: { color: '#5a6b5a' } },
  series: trendData.value.series.map(s => ({
    name: s.name,
    type: 'line',
    data: s.data,
    smooth: true,
    symbol: 'circle',
    symbolSize: 6
  }))
}))

const confidenceBarOption = computed(() => ({
  tooltip: { trigger: 'axis' },
  grid: { left: 80, right: 20, top: 20, bottom: 40 },
  color: COLORS,
  xAxis: { type: 'value', max: 1, axisLabel: { color: '#5a6b5a', formatter: v => (v * 100) + '%' } },
  yAxis: {
    type: 'category',
    data: confidenceData.value.map(d => d.behavior),
    axisLabel: { color: '#5a6b5a' }
  },
  series: [
    {
      name: '平均置信度',
      type: 'bar',
      data: confidenceData.value.map(d => d.avg),
      barWidth: 16,
      itemStyle: { borderRadius: [0, 4, 4, 0], color: '#2d8a4e' },
      label: { show: true, position: 'right', formatter: p => (p.value * 100).toFixed(1) + '%', color: '#5a6b5a' }
    },
    {
      name: '最小值',
      type: 'bar',
      data: confidenceData.value.map(d => d.min),
      barWidth: 8,
      itemStyle: { color: '#e74c3c', opacity: 0.6 }
    },
    {
      name: '最大值',
      type: 'bar',
      data: confidenceData.value.map(d => d.max),
      barWidth: 8,
      itemStyle: { color: '#66bb6a', opacity: 0.6 }
    }
  ]
}))

const loadAll = async () => {
  loading.value = true
  try {
    const [distRes, statRes, trendRes, confRes] = await Promise.all([
      getBehaviorDistribution(),
      getStatistics(),
      getTrend(),
      getConfidenceStats()
    ])
    distributionData.value = distRes.data || []
    tableData.value = statRes.data || []
    trendData.value = trendRes.data || { task_ids: [], series: [] }
    confidenceData.value = confRes.data || []
  } catch {
    ElMessage.error('加载数据失败')
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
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

.chart-row {
  margin-bottom: 16px;
}

.chart-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
  border: 1px solid #e8f5e9;

  .card-title {
    font-size: 15px;
    font-weight: 600;
    color: #2c3e2d;
    margin-bottom: 12px;
  }

  .chart {
    height: 300px;
    width: 100%;
  }

  .chart-wide {
    height: 320px;
  }
}

.table-card {
  background: #fff;
  border-radius: 12px;
  padding: 20px;
  box-shadow: 0 2px 12px rgba(45, 138, 78, 0.06);
  border: 1px solid #e8f5e9;

  .card-title {
    font-size: 15px;
    font-weight: 600;
    color: #2c3e2d;
    margin-bottom: 12px;
  }
}

:deep(.el-table) {
  --el-table-header-bg-color: #f1f8f2;
  --el-table-header-text-color: #2c3e2d;
  --el-table-row-hover-bg-color: #e8f5e9;
}
</style>

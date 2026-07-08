<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>消息趋势分析</span>
          <div class="header-controls">
            <el-radio-group v-model="period" @change="onPeriodChange">
              <el-radio-button label="daily">按日</el-radio-button>
              <el-radio-button label="weekly">按周</el-radio-button>
              <el-radio-button label="monthly">按月</el-radio-button>
            </el-radio-group>
            <el-input-number v-model="limit" :min="7" :max="400" :step="30" size="small" @change="loadTrend" />
            <el-button size="small" @click="loadTrend">刷新</el-button>
          </div>
        </div>
      </template>
      <e-chart v-if="trendOption" :option="trendOption" height="360px" />
      <div v-else class="empty-tip">暂无趋势数据</div>
    </el-card>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>
            <div class="card-header">
              <span>时段详情</span>
              <el-select v-model="selectedKey" placeholder="选择时段" size="small" filterable @change="loadPeriod" style="width: 180px">
                <el-option v-for="k in availableKeys" :key="k" :label="k" :value="k" />
              </el-select>
            </div>
          </template>
          <template v-if="periodData">
            <el-descriptions :column="1" border size="small">
              <el-descriptions-item label="时段">{{ periodData.key }}</el-descriptions-item>
              <el-descriptions-item label="总消息">{{ formatNumber(periodData.total) }}</el-descriptions-item>
              <el-descriptions-item label="命令消息">{{ formatNumber(periodData.command_messages) }}</el-descriptions-item>
              <el-descriptions-item label="其他消息">{{ formatNumber(periodData.other_messages) }}</el-descriptions-item>
            </el-descriptions>
          </template>
          <div v-else class="empty-tip">请选择时段查看详情</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>该时段命令分布</template>
          <e-chart v-if="periodCommandOption" :option="periodCommandOption" height="300px" />
          <div v-else class="empty-tip">暂无数据</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>全局命令使用排行</template>
      <e-chart v-if="allCommandOption" :option="allCommandOption" height="400px" />
      <div v-else class="empty-tip">暂无命令数据</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import EChart from '../components/EChart.vue'
import { getTrend, getPeriod, getCommandStats } from '../api/stats'
import { formatNumber } from '../utils/format'

const period = ref('daily')
const limit = ref(90)
const trendPoints = ref([])
const selectedKey = ref('')
const periodData = ref(null)
const allCommands = ref([])

const availableKeys = computed(() =>
  [...trendPoints.value].map((p) => p.key).reverse()
)

const trendOption = computed(() => {
  if (!trendPoints.value.length) return null
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['总消息', '命令', '其他'] },
    grid: { left: 40, right: 20, top: 40, bottom: 60 },
    xAxis: { type: 'category', data: trendPoints.value.map((p) => p.key), axisLabel: { rotate: 45 } },
    yAxis: { type: 'value', minInterval: 1 },
    dataZoom: [{ type: 'inside' }, { type: 'slider', height: 18 }],
    series: [
      { name: '总消息', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.total) },
      { name: '命令', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.command) },
      { name: '其他', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.other) }
    ]
  }
})

const periodCommandOption = computed(() => {
  const cmds = periodData.value?.commands
  if (!cmds || !Object.keys(cmds).length) return null
  const entries = Object.entries(cmds).sort((a, b) => b[1] - a[1]).slice(0, 12)
  return {
    tooltip: { trigger: 'item' },
    legend: { type: 'scroll', bottom: 0 },
    series: [
      {
        type: 'pie',
        radius: ['35%', '65%'],
        data: entries.map(([name, value]) => ({ name, value })),
        label: { formatter: '{b}: {c}' }
      }
    ]
  }
})

const allCommandOption = computed(() => {
  if (!allCommands.value.length) return null
  const items = allCommands.value.slice(0, 20)
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 100, right: 20, top: 20, bottom: 20 },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: { type: 'category', data: items.map((c) => c.command).reverse() },
    series: [
      {
        name: '调用次数',
        type: 'bar',
        data: items.map((c) => c.count).reverse(),
        itemStyle: { color: '#67c23a', borderRadius: [0, 4, 4, 0] }
      }
    ]
  }
})

function onPeriodChange() {
  selectedKey.value = ''
  periodData.value = null
  loadTrend()
}

async function loadTrend() {
  const data = await getTrend(period.value, limit.value)
  trendPoints.value = data.points || []
  // 默认选最近一个时段
  if (trendPoints.value.length && !selectedKey.value) {
    selectedKey.value = trendPoints.value[trendPoints.value.length - 1].key
    loadPeriod()
  }
}

async function loadPeriod() {
  if (!selectedKey.value) return
  const data = await getPeriod(period.value, selectedKey.value)
  periodData.value = data
}

async function loadAllCommands() {
  const data = await getCommandStats()
  allCommands.value = data || []
}

onMounted(() => {
  loadTrend()
  loadAllCommands()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.header-controls {
  display: flex;
  align-items: center;
  gap: 10px;
}
</style>

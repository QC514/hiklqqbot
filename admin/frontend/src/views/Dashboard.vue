<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="kpi-card">
          <div class="kpi-value">{{ formatNumber(overview.total_messages) }}</div>
          <div class="kpi-label">总消息数</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="kpi-card">
          <div class="kpi-value" style="color: #67c23a">{{ formatNumber(overview.command_messages) }}</div>
          <div class="kpi-label">命令消息</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="kpi-card">
          <div class="kpi-value" style="color: #e6a23c">{{ formatNumber(overview.group_count) }}</div>
          <div class="kpi-label">群组数</div>
        </el-card>
      </el-col>
      <el-col :xs="12" :sm="12" :md="6">
        <el-card class="kpi-card">
          <div class="kpi-value" style="color: #f56c6c">{{ formatNumber(overview.user_count) }}</div>
          <div class="kpi-label">用户数</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>消息趋势（最近 30 天）</span>
          <el-radio-group v-model="trendPeriod" size="small" @change="loadTrend">
            <el-radio-button label="daily">日</el-radio-button>
            <el-radio-button label="weekly">周</el-radio-button>
            <el-radio-button label="monthly">月</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <e-chart v-if="trendOption" :option="trendOption" height="320px" />
      <div v-else class="empty-tip">暂无趋势数据</div>
    </el-card>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>最活跃群组 Top 5</template>
          <el-table :data="overview.top_groups" size="small" v-if="overview.top_groups?.length">
            <el-table-column label="展示 ID" prop="display_id">
              <template #default="{ row }">
                <span class="display-id" @click="goGroup(row.display_id)">{{ row.display_id }}</span>
              </template>
            </el-table-column>
            <el-table-column label="消息数" prop="messages" width="100" align="right">
              <template #default="{ row }">{{ formatNumber(row.messages) }}</template>
            </el-table-column>
          </el-table>
          <div v-else class="empty-tip">暂无数据</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>最活跃用户 Top 5</template>
          <el-table :data="overview.top_users" size="small" v-if="overview.top_users?.length">
            <el-table-column label="展示 ID" prop="display_id">
              <template #default="{ row }">
                <span class="display-id" @click="goUser(row.display_id)">{{ row.display_id }}</span>
              </template>
            </el-table-column>
            <el-table-column label="消息数" prop="messages" width="100" align="right">
              <template #default="{ row }">{{ formatNumber(row.messages) }}</template>
            </el-table-column>
          </el-table>
          <div v-else class="empty-tip">暂无数据</div>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>热门命令 Top 8</template>
      <e-chart v-if="commandOption" :option="commandOption" height="280px" />
      <div v-else class="empty-tip">暂无命令数据</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import EChart from '../components/EChart.vue'
import { getOverview, getTrend } from '../api/stats'
import { formatNumber } from '../utils/format'

const router = useRouter()

const overview = reactive({
  total_messages: 0,
  command_messages: 0,
  other_messages: 0,
  group_count: 0,
  user_count: 0,
  command_count: 0,
  top_groups: [],
  top_users: [],
  top_commands: []
})

const trendPeriod = ref('daily')
const trendPoints = ref([])

const trendOption = computed(() => {
  if (!trendPoints.value.length) return null
  return {
    tooltip: { trigger: 'axis' },
    legend: { data: ['总消息', '命令', '其他'] },
    grid: { left: 40, right: 20, top: 40, bottom: 40 },
    xAxis: { type: 'category', data: trendPoints.value.map((p) => p.key), axisLabel: { rotate: 30 } },
    yAxis: { type: 'value', minInterval: 1 },
    series: [
      { name: '总消息', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.total), areaStyle: { opacity: 0.1 } },
      { name: '命令', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.command) },
      { name: '其他', type: 'line', smooth: true, data: trendPoints.value.map((p) => p.other) }
    ]
  }
})

const commandOption = computed(() => {
  if (!overview.top_commands?.length) return null
  const cmds = overview.top_commands
  return {
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 80, right: 20, top: 20, bottom: 20 },
    xAxis: { type: 'value', minInterval: 1 },
    yAxis: { type: 'category', data: cmds.map((c) => c.command).reverse() },
    series: [
      {
        name: '调用次数',
        type: 'bar',
        data: cmds.map((c) => c.count).reverse(),
        itemStyle: { color: '#409eff', borderRadius: [0, 4, 4, 0] }
      }
    ]
  }
})

function goGroup(id) {
  router.push({ name: 'GroupDetail', params: { id } })
}
function goUser(id) {
  router.push({ name: 'UserDetail', params: { id } })
}

async function loadOverview() {
  const data = await getOverview()
  Object.assign(overview, data)
}

async function loadTrend() {
  const data = await getTrend(trendPeriod.value, 30)
  trendPoints.value = data.points || []
}

onMounted(() => {
  loadOverview()
  loadTrend()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>

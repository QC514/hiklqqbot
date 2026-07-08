<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :xs="24" :md="8">
        <el-card class="page-card">
          <template #header>黑名单统计</template>
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item label="总数">{{ stats.total || 0 }}</el-descriptions-item>
            <el-descriptions-item label="用户">{{ stats.users || 0 }}</el-descriptions-item>
            <el-descriptions-item label="群组">{{ stats.groups || 0 }}</el-descriptions-item>
            <el-descriptions-item label="临时封禁">{{ stats.temporary || 0 }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="16">
        <el-card class="page-card">
          <template #header>添加黑名单</template>
          <el-form :model="form" label-width="90px" size="small">
            <el-form-item label="类型">
              <el-radio-group v-model="form.target_type">
                <el-radio label="user">用户</el-radio>
                <el-radio label="group">群组</el-radio>
              </el-radio-group>
            </el-form-item>
            <el-form-item label="目标 ID">
              <el-input v-model="form.target_id" placeholder="真实 openid" />
            </el-form-item>
            <el-form-item label="原因">
              <el-input v-model="form.reason" placeholder="封禁原因（可选）" />
            </el-form-item>
            <el-form-item label="有效期">
              <el-select v-model="form.expires_in" style="width: 100%">
                <el-option label="永久" :value="null" />
                <el-option label="1 小时" :value="3600" />
                <el-option label="1 天" :value="86400" />
                <el-option label="1 周" :value="604800" />
                <el-option label="1 个月" :value="2592000" />
              </el-select>
            </el-form-item>
            <el-form-item>
              <el-button type="danger" @click="onAdd">加入黑名单</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <el-tabs v-model="activeTab" @tab-change="loadList">
            <el-tab-pane label="用户黑名单" name="user" />
            <el-tab-pane label="群组黑名单" name="group" />
          </el-tabs>
          <div class="header-controls">
            <el-button size="small" @click="loadList">刷新</el-button>
            <el-popconfirm :title="`确定清空全部${activeTab === 'user' ? '用户' : '群组'}黑名单？`" @confirm="onClear">
              <template #reference>
                <el-button type="danger" size="small">清空当前类型</el-button>
              </template>
            </el-popconfirm>
            <el-popconfirm title="确定清空所有黑名单？" @confirm="onClearAll">
              <template #reference>
                <el-button type="danger" plain size="small">清空全部</el-button>
              </template>
            </el-popconfirm>
          </div>
        </div>
      </template>

      <el-table :data="items" v-loading="loading" size="small" stripe>
        <el-table-column label="展示 ID" min-width="110">
          <template #default="{ row }">
            <span class="display-id">{{ row.display_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="真实 ID" min-width="200" show-overflow-tooltip>
          <template #default="{ row }"><span class="real-id">{{ row.id }}</span></template>
        </el-table-column>
        <el-table-column label="原因" prop="reason" min-width="120" show-overflow-tooltip />
        <el-table-column label="添加人" prop="added_by" width="110" />
        <el-table-column label="添加时间" width="160">
          <template #default="{ row }">{{ row.added_time }}</template>
        </el-table-column>
        <el-table-column label="过期" width="120">
          <template #default="{ row }">
            <el-tag :type="row.expires_at ? 'warning' : 'info'" size="small">
              {{ expiresRemaining(row.expires_at) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <el-popconfirm title="确定移出黑名单？" @confirm="onRemove(row.id)">
              <template #reference>
                <el-button type="danger" link size="small">移除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="!items.length" class="empty-tip">暂无黑名单记录</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  getBlacklist,
  getBlacklistStats,
  addBlacklist,
  removeBlacklist,
  clearBlacklist
} from '../api/blacklist'
import { expiresRemaining } from '../utils/format'

const activeTab = ref('user')
const items = ref([])
const stats = ref({})
const loading = ref(false)
const form = reactive({
  target_type: 'user',
  target_id: '',
  reason: '',
  expires_in: null
})

async function loadList() {
  loading.value = true
  try {
    const data = await getBlacklist(activeTab.value)
    items.value = data.items || []
  } finally {
    loading.value = false
  }
}

async function loadStats() {
  stats.value = await getBlacklistStats()
}

async function onAdd() {
  if (!form.target_id.trim()) {
    ElMessage.warning('请输入目标 ID')
    return
  }
  await addBlacklist({
    target_type: form.target_type,
    target_id: form.target_id.trim(),
    reason: form.reason,
    expires_in: form.expires_in
  })
  ElMessage.success('已加入黑名单')
  form.target_id = ''
  form.reason = ''
  loadList()
  loadStats()
}

async function onRemove(targetId) {
  await removeBlacklist(targetId)
  ElMessage.success('已移出黑名单')
  loadList()
  loadStats()
}

async function onClear() {
  const data = await clearBlacklist(activeTab.value)
  ElMessage.success(`已清空 ${data.cleared} 条`)
  loadList()
  loadStats()
}

async function onClearAll() {
  const data = await clearBlacklist(null)
  ElMessage.success(`已清空 ${data.cleared} 条`)
  loadList()
  loadStats()
}

onMounted(() => {
  loadList()
  loadStats()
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
  gap: 8px;
}
</style>

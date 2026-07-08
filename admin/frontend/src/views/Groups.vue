<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>群组列表（共 {{ total }} 个）</span>
          <div class="header-controls">
            <el-input v-model="keyword" placeholder="按展示 ID 搜索" clearable size="small" style="width: 200px" @keyup.enter="onSearch" @clear="onSearch" />
            <el-button size="small" @click="onSearch">搜索</el-button>
            <el-button size="small" @click="loadData">刷新</el-button>
          </div>
        </div>
      </template>

      <el-table :data="items" v-loading="loading" size="small" stripe>
        <el-table-column label="展示 ID" min-width="120">
          <template #default="{ row }">
            <span class="display-id" @click="goDetail(row.display_id)">{{ row.display_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="真实 ID" min-width="200" show-overflow-tooltip>
          <template #default="{ row }"><span class="real-id">{{ row.real_id }}</span></template>
        </el-table-column>
        <el-table-column label="成员数" prop="member_count" width="90" align="right" />
        <el-table-column label="加入时间" width="170">
          <template #default="{ row }">{{ formatTime(row.join_time) }}</template>
        </el-table-column>
        <el-table-column label="最近活跃" width="170">
          <template #default="{ row }">
            <el-tooltip :content="formatTime(row.last_active)" placement="top">
              <span>{{ relativeTime(row.last_active) }}</span>
            </el-tooltip>
          </template>
        </el-table-column>
        <el-table-column label="主动消息" width="100" align="center">
          <template #default="{ row }">
            <el-tag :type="row.can_send_proactive_msg ? 'success' : 'info'" size="small">
              {{ row.can_send_proactive_msg ? '允许' : '禁止' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" align="center">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="goDetail(row.display_id)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>

      <div class="pagination">
        <el-pagination
          v-model:current-page="page"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[20, 50, 100, 200]"
          layout="total, sizes, prev, pager, next"
          @current-change="loadData"
          @size-change="loadData"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { getGroups } from '../api/entities'
import { formatTime, relativeTime } from '../utils/format'

const router = useRouter()

const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
const loading = ref(false)

async function loadData() {
  loading.value = true
  try {
    const data = await getGroups({ page: page.value, page_size: pageSize.value, keyword: keyword.value })
    items.value = data.items || []
    total.value = data.total || 0
  } finally {
    loading.value = false
  }
}

function onSearch() {
  page.value = 1
  loadData()
}

function goDetail(id) {
  router.push({ name: 'GroupDetail', params: { id } })
}

loadData()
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
.pagination {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

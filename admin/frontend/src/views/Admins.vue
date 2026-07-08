<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>管理员列表（{{ items.length }} 人）</span>
          <div class="header-controls">
            <el-input v-model="newUserId" placeholder="用户真实 openid" size="small" style="width: 280px" />
            <el-button type="primary" size="small" @click="onAdd">添加管理员</el-button>
            <el-button size="small" @click="loadData">刷新</el-button>
          </div>
        </div>
      </template>

      <el-alert
        title="说明"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 12px"
      >
        管理员列表与 QQ 聊天里的 <code>/hiklqqbot_admin</code> 共享同一份数据库。这里添加后，对应 openid 的用户即可执行管理命令。
      </el-alert>

      <el-table :data="items" v-loading="loading" size="small" stripe>
        <el-table-column label="#" type="index" width="60" />
        <el-table-column label="用户 openid" min-width="300">
          <template #default="{ row }"><span class="real-id">{{ row }}</span></template>
        </el-table-column>
        <el-table-column label="操作" width="120" align="center">
          <template #default="{ row }">
            <el-popconfirm title="确定移除该管理员？" @confirm="onRemove(row)">
              <template #reference>
                <el-button type="danger" link size="small">移除</el-button>
              </template>
            </el-popconfirm>
          </template>
        </el-table-column>
      </el-table>
      <div v-if="!items.length" class="empty-tip">暂无管理员</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAdmins, addAdmin, removeAdmin } from '../api/admin'

const items = ref([])
const newUserId = ref('')
const loading = ref(false)

async function loadData() {
  loading.value = true
  try {
    const data = await getAdmins()
    items.value = data.items || []
  } finally {
    loading.value = false
  }
}

async function onAdd() {
  if (!newUserId.value.trim()) {
    ElMessage.warning('请输入用户 openid')
    return
  }
  await addAdmin(newUserId.value.trim())
  ElMessage.success('已添加')
  newUserId.value = ''
  loadData()
}

async function onRemove(userId) {
  await removeAdmin(userId)
  ElMessage.success('已移除')
  loadData()
}

onMounted(loadData)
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

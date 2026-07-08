<template>
  <div class="page-container">
    <el-page-header @back="$router.back()" class="page-card">
      <template #content>用户详情 - {{ detail.display_id }}</template>
    </el-page-header>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>基本信息</template>
          <div class="user-head" v-if="detail.display_id">
            <el-avatar :size="56" :src="detail.avatar" v-if="detail.avatar" />
            <div class="user-meta">
              <div class="user-name">{{ detail.username || '(未知名)' }}</div>
              <div class="real-id">{{ detail.display_id }} · {{ detail.real_id }}</div>
            </div>
          </div>
          <el-descriptions :column="1" border size="small" v-if="detail.display_id" style="margin-top: 16px">
            <el-descriptions-item label="首次出现">{{ formatTime(detail.first_seen) }}</el-descriptions-item>
            <el-descriptions-item label="最近活跃">{{ formatTime(detail.last_active) }}</el-descriptions-item>
            <el-descriptions-item label="是否好友">
              <el-tag :type="detail.is_friend ? 'success' : 'info'" size="small">{{ detail.is_friend ? '是' : '否' }}</el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="主动消息">
              <el-tag :type="detail.can_send_proactive_msg ? 'success' : 'info'" size="small">{{ detail.can_send_proactive_msg ? '允许' : '禁止' }}</el-tag>
            </el-descriptions-item>
          </el-descriptions>
          <div v-else class="empty-tip">加载中...</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>活跃度</template>
          <el-descriptions :column="1" border size="small" v-if="detail.usage">
            <el-descriptions-item label="总消息">{{ formatNumber(detail.usage.total_messages) }}</el-descriptions-item>
            <el-descriptions-item label="命令消息">{{ formatNumber(detail.usage.command_messages) }}</el-descriptions-item>
            <el-descriptions-item label="其他消息">{{ formatNumber(detail.usage.other_messages) }}</el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>所在群组（{{ detail.group_count || 0 }} 个）</template>
      <el-table :data="groups" size="small" stripe>
        <el-table-column label="展示 ID" min-width="120">
          <template #default="{ row }">
            <span class="display-id" @click="$router.push({ name: 'GroupDetail', params: { id: row.display_id } })">{{ row.display_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="真实 ID" min-width="200" show-overflow-tooltip>
          <template #default="{ row }"><span class="real-id">{{ row.real_id }}</span></template>
        </el-table-column>
      </el-table>
      <div v-if="!groups.length" class="empty-tip">暂未加入任何群</div>
    </el-card>

    <el-card class="page-card">
      <template #header>用户名历史</template>
      <el-timeline v-if="history.length">
        <el-timeline-item v-for="(h, i) in history" :key="i" :timestamp="formatTime(h.first_seen)" placement="top">
          {{ h.name || '(空)' }}
          <span class="real-id" style="margin-left: 8px">最近活跃 {{ relativeTime(h.last_active) }}</span>
        </el-timeline-item>
      </el-timeline>
      <div v-else class="empty-tip">暂无用户名历史</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getUserDetail } from '../api/entities'
import { formatTime, relativeTime, formatNumber } from '../utils/format'

const route = useRoute()
const detail = ref({})
const groups = ref([])
const history = ref([])

async function load() {
  const data = await getUserDetail(route.params.id)
  detail.value = data
  groups.value = data.groups || []
  history.value = data.username_history || []
}

onMounted(load)
</script>

<style scoped>
.user-head {
  display: flex;
  align-items: center;
  gap: 14px;
}
.user-name {
  font-size: 16px;
  font-weight: 600;
}
</style>

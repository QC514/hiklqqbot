<template>
  <div class="page-container">
    <el-page-header @back="$router.back()" class="page-card">
      <template #content>群组详情 - {{ detail.display_id }}</template>
    </el-page-header>

    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>基本信息</template>
          <el-descriptions :column="1" border size="small" v-if="detail.display_id">
            <el-descriptions-item label="展示 ID">{{ detail.display_id }}</el-descriptions-item>
            <el-descriptions-item label="真实 ID"><span class="real-id">{{ detail.real_id }}</span></el-descriptions-item>
            <el-descriptions-item label="成员数">{{ detail.member_count }}</el-descriptions-item>
            <el-descriptions-item label="加入时间">{{ formatTime(detail.join_time) }}</el-descriptions-item>
            <el-descriptions-item label="最近活跃">{{ formatTime(detail.last_active) }}</el-descriptions-item>
            <el-descriptions-item label="添加人"><span class="real-id">{{ detail.added_by || '-' }}</span></el-descriptions-item>
            <el-descriptions-item label="主动消息">
              <el-tag :type="detail.can_send_proactive_msg ? 'success' : 'info'" size="small">
                {{ detail.can_send_proactive_msg ? '允许' : '禁止' }}
              </el-tag>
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
      <template #header>群成员（{{ detail.member_count || 0 }} 人）</template>
      <el-table :data="members" size="small" stripe>
        <el-table-column label="展示 ID" min-width="120">
          <template #default="{ row }">
            <span class="display-id" @click="$router.push({ name: 'UserDetail', params: { id: row.display_id } })">{{ row.display_id }}</span>
          </template>
        </el-table-column>
        <el-table-column label="真实 ID" min-width="200" show-overflow-tooltip>
          <template #default="{ row }"><span class="real-id">{{ row.real_id }}</span></template>
        </el-table-column>
      </el-table>
      <div v-if="!members.length" class="empty-tip">暂无成员</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { getGroupDetail } from '../api/entities'
import { formatTime, formatNumber } from '../utils/format'

const route = useRoute()
const detail = ref({})
const members = ref([])

async function load() {
  const data = await getGroupDetail(route.params.id)
  detail.value = data
  members.value = data.members || []
}

onMounted(load)
</script>

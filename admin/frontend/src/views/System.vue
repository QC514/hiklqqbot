<template>
  <div class="page-container">
    <el-row :gutter="16">
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>系统配置</template>
          <el-descriptions :column="1" border size="small" v-if="info.config">
            <el-descriptions-item v-for="(v, k) in info.config" :key="k" :label="k">
              {{ String(v) }}
            </el-descriptions-item>
          </el-descriptions>
          <div v-else class="empty-tip">加载中...</div>
        </el-card>
      </el-col>
      <el-col :xs="24" :md="12">
        <el-card class="page-card">
          <template #header>运行状态</template>
          <el-descriptions :column="1" border size="small" v-if="info.config">
            <el-descriptions-item label="服务器时间">{{ formatTime(info.server_time) }}</el-descriptions-item>
            <el-descriptions-item label="维护模式">
              <el-tag :type="info.maintenance_mode ? 'warning' : 'success'" size="small">
                {{ info.maintenance_mode ? '开启' : '关闭' }}
              </el-tag>
            </el-descriptions-item>
            <el-descriptions-item label="管理员数">{{ info.admin_count }}</el-descriptions-item>
            <el-descriptions-item label="黑名单统计">
              总 {{ info.blacklist_stats?.total || 0 }}（用户 {{ info.blacklist_stats?.users || 0 }} / 群 {{ info.blacklist_stats?.groups || 0 }}）
            </el-descriptions-item>
            <el-descriptions-item label="机器人 openid">
              <span class="real-id">{{ info.bot_openid || '未绑定' }}</span>
              <span class="real-id" v-if="info.bot_openid_bound_by">（由 {{ info.bot_openid_bound_by }} 绑定）</span>
            </el-descriptions-item>
          </el-descriptions>
        </el-card>
      </el-col>
    </el-row>

    <el-card class="page-card">
      <template #header>绑定机器人 openid</template>
      <el-alert
        title="说明"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      >
        全量消息模式下，框架需要知道机器人自身的 openid 才能正确剥离 @ 前缀。正常情况下由 QQ 内「@机器人 /绑定机器人openid」完成；此处可手动绑定。
      </el-alert>
      <el-form label-width="140px" size="small">
        <el-form-item label="机器人 openid">
          <el-input v-model="botOpenid" placeholder="机器人自身的 openid" style="width: 380px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="onBind">保存</el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card class="page-card">
      <template #header>
        <div class="card-header">
          <span>数据库健康检查</span>
          <el-button size="small" @click="loadHealth">检查</el-button>
        </div>
      </template>
      <el-descriptions :column="1" border size="small" v-if="health">
        <el-descriptions-item label="数据库状态">
          <el-tag :type="health.db_ok ? 'success' : 'danger'" size="small">
            {{ health.db_ok ? '正常' : '异常' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="总消息数">{{ formatNumber(health.total_messages) }}</el-descriptions-item>
        <el-descriptions-item label="群组数">{{ formatNumber(health.group_count) }}</el-descriptions-item>
        <el-descriptions-item label="用户数">{{ formatNumber(health.user_count) }}</el-descriptions-item>
      </el-descriptions>
      <div v-else class="empty-tip">点击「检查」按钮查看数据库状态</div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getSystemInfo, setBotOpenid, getSystemHealth } from '../api/system'
import { formatTime, formatNumber } from '../utils/format'

const info = reactive({ config: null, server_time: 0, maintenance_mode: false, admin_count: 0, blacklist_stats: {}, bot_openid: '', bot_openid_bound_by: '' })
const botOpenid = ref('')
const health = ref(null)

async function loadInfo() {
  const data = await getSystemInfo()
  Object.assign(info, data)
  botOpenid.value = data.bot_openid || ''
}

async function onBind() {
  if (!botOpenid.value.trim()) {
    ElMessage.warning('请输入 openid')
    return
  }
  await setBotOpenid(botOpenid.value.trim())
  ElMessage.success('已绑定')
  loadInfo()
}

async function loadHealth() {
  health.value = await getSystemHealth()
}

onMounted(loadInfo)
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>

<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>维护模式</template>
      <el-alert
        :title="enabled ? '维护模式已开启' : '维护模式已关闭'"
        :type="enabled ? 'warning' : 'success'"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      >
        维护模式开启期间，非管理员用户将无法执行任何命令（管理员不受影响）。
      </el-alert>

      <div class="switch-row">
        <span class="switch-label">当前状态：</span>
        <el-tag :type="enabled ? 'warning' : 'success'" size="large">
          {{ enabled ? '维护中' : '正常运行' }}
        </el-tag>
        <el-switch
          v-model="enabled"
          :loading="loading"
          active-text="开启"
          inactive-text="关闭"
          style="margin-left: 24px"
          @change="onToggle"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getMaintenance, setMaintenance } from '../api/admin'

const enabled = ref(false)
const loading = ref(false)

async function load() {
  const data = await getMaintenance()
  enabled.value = data.enabled
}

async function onToggle(val) {
  loading.value = true
  try {
    // 乐观更新失败时回滚
    const prev = !val
    try {
      await setMaintenance(val)
      ElMessage.success(`维护模式已${val ? '开启' : '关闭'}`)
    } catch {
      enabled.value = prev
    }
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.switch-row {
  display: flex;
  align-items: center;
}
.switch-label {
  font-size: 14px;
  color: #606266;
}
</style>

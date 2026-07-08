<template>
  <div class="page-container">
    <el-tabs v-model="activeTab">
      <el-tab-pane label="菜单排版配置" name="config">
        <el-card class="page-card">
          <template #header>
            <div class="card-header">
              <span>menu_config.json</span>
              <div>
                <el-button size="small" @click="onResetConfig">重置</el-button>
                <el-button type="primary" size="small" :loading="saving" @click="onSaveConfig">保存并重载</el-button>
              </div>
            </div>
          </template>
          <el-alert
            title="提示"
            type="info"
            :closable="false"
            show-icon
            style="margin-bottom: 12px"
          >
            直接编辑 JSON。以 <code>_</code> 开头的键是注释，保存时会保留。保存后会自动重载插件生效。
          </el-alert>
          <el-input
            v-model="configStr"
            type="textarea"
            :rows="24"
            class="json-editor"
            spellcheck="false"
          />
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="菜单介绍文案" name="intro">
        <el-card class="page-card">
          <template #header>
            <div class="card-header">
              <span>menu_intro.json</span>
              <div>
                <el-button size="small" @click="onResetIntro">重置</el-button>
                <el-button type="primary" size="small" :loading="saving" @click="onSaveIntro">保存并重载</el-button>
              </div>
            </div>
          </template>
          <el-alert
            title="提示"
            type="info"
            :closable="false"
            show-icon
            style="margin-bottom: 12px"
          >
            root 为顶层介绍；categories 的 key 为分类路径（如「管理」或「工具/媒体」）。
          </el-alert>
          <el-input
            v-model="introStr"
            type="textarea"
            :rows="20"
            class="json-editor"
            spellcheck="false"
          />
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getMenuConfig, saveMenuConfig, getMenuIntro, saveMenuIntro } from '../api/menu'

const activeTab = ref('config')
const saving = ref(false)
const configStr = ref('')
const introStr = ref('')

async function loadConfig() {
  const data = await getMenuConfig()
  configStr.value = JSON.stringify(data.config || {}, null, 2)
}

async function loadIntro() {
  const data = await getMenuIntro()
  introStr.value = JSON.stringify(data.intro || {}, null, 2)
}

function onResetConfig() {
  loadConfig()
}

function onResetIntro() {
  loadIntro()
}

async function onSaveConfig() {
  let parsed
  try {
    parsed = JSON.parse(configStr.value)
  } catch {
    ElMessage.error('JSON 格式错误')
    return
  }
  saving.value = true
  try {
    await saveMenuConfig(parsed)
    ElMessage.success('已保存并重载')
  } finally {
    saving.value = false
  }
}

async function onSaveIntro() {
  let parsed
  try {
    parsed = JSON.parse(introStr.value)
  } catch {
    ElMessage.error('JSON 格式错误')
    return
  }
  saving.value = true
  try {
    await saveMenuIntro(parsed)
    ElMessage.success('已保存并重载')
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadConfig()
  loadIntro()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.json-editor :deep(.el-textarea__inner) {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 13px;
}
</style>

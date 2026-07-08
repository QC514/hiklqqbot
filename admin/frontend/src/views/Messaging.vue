<template>
  <div class="page-container">
    <el-card class="page-card">
      <template #header>消息测试台</template>
      <el-alert
        title="提示"
        type="info"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      >
        群聊主动消息受 QQ 平台限制；被动消息需填写 msg_id（群）或 event_id（私聊）。markdown / 富媒体等高级消息类型需配合对应字段对象。
      </el-alert>

      <el-form :model="form" label-width="110px" size="small">
        <el-form-item label="目标类型">
          <el-radio-group v-model="form.target_type">
            <el-radio label="group">群聊</el-radio>
            <el-radio label="private">私聊</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="目标 ID">
          <el-input v-model="form.target_id" :placeholder="form.target_type === 'group' ? '群 openid' : '用户 openid'" />
        </el-form-item>
        <el-form-item label="消息类型">
          <el-select v-model="form.msg_type" style="width: 200px">
            <el-option label="文本 (0)" :value="0" />
            <el-option label="Markdown (2)" :value="2" />
            <el-option label="富媒体 (7)" :value="7" />
          </el-select>
        </el-form-item>
        <el-form-item label="文本内容" v-if="form.msg_type === 0 || form.msg_type === 2">
          <el-input v-model="form.content" type="textarea" :rows="3" placeholder="消息文本内容" />
        </el-form-item>
        <el-form-item label="Markdown" v-if="form.msg_type === 2">
          <el-input v-model="markdownStr" type="textarea" :rows="4" placeholder='JSON 对象，如 {"content":"# 标题"}' />
        </el-form-item>
        <el-form-item label="被动字段">
          <el-input v-model="form.msg_id" :placeholder="form.target_type === 'group' ? '要回复的消息 ID (msg_id)' : '私聊无需填此项'" v-if="form.target_type === 'group'" />
          <el-input v-model="form.event_id" placeholder="前置事件 ID (event_id)" v-if="form.target_type === 'private'" style="margin-top: 8px" />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" :loading="sending" @click="onSend">发送</el-button>
        </el-form-item>
      </el-form>

      <el-divider />

      <div class="result-title">发送结果：</div>
      <el-input
        v-model="resultStr"
        type="textarea"
        :rows="10"
        readonly
        placeholder="发送后此处显示 API 返回结果"
      />
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive } from 'vue'
import { ElMessage } from 'element-plus'
import { sendMessage } from '../api/plugins'

const sending = ref(false)
const markdownStr = ref('')
const resultStr = ref('')
const form = reactive({
  target_type: 'group',
  target_id: '',
  msg_type: 0,
  content: '',
  msg_id: '',
  event_id: ''
})

async function onSend() {
  if (!form.target_id.trim()) {
    ElMessage.warning('请填写目标 ID')
    return
  }
  if ((form.msg_type === 0 || form.msg_type === 2) && !form.content) {
    ElMessage.warning('请填写文本内容')
    return
  }

  const payload = {
    target_type: form.target_type,
    target_id: form.target_id.trim(),
    msg_type: form.msg_type,
    content: form.content,
    msg_id: form.msg_id || null,
    event_id: form.event_id || null
  }

  if (form.msg_type === 2) {
    try {
      payload.markdown = markdownStr.value ? JSON.parse(markdownStr.value) : null
    } catch {
      ElMessage.error('Markdown JSON 格式错误')
      return
    }
  }

  sending.value = true
  try {
    const data = await sendMessage(payload)
    resultStr.value = JSON.stringify(data, null, 2)
    ElMessage.success('发送成功')
  } catch (e) {
    resultStr.value = e.message || '发送失败'
  } finally {
    sending.value = false
  }
}
</script>

<style scoped>
.result-title {
  margin-bottom: 8px;
  font-size: 13px;
  color: #606266;
}
</style>

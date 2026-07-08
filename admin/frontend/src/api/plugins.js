import client from './client'

// 插件列表 + 分类树
export function getPlugins(showHidden = false) {
  return client.get('/plugins', { params: { show_hidden: showHidden } })
}

// 重载插件
export function reloadPlugins() {
  return client.post('/plugins/reload')
}

// 发送测试消息
export function sendMessage(data) {
  return client.post('/messaging/send', data)
}

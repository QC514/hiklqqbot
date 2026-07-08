import client from './client'

// 系统信息
export function getSystemInfo() {
  return client.get('/system')
}

// 绑定机器人 openid
export function setBotOpenid(botOpenid) {
  return client.put('/system/bot-openid', { bot_openid: botOpenid })
}

// 系统健康检查
export function getSystemHealth() {
  return client.get('/system/health')
}

// 健康检查（无需鉴权）
export function getPublicHealth() {
  return client.get('/health')
}

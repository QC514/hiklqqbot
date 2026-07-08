import client from './client'

// 管理员列表
export function getAdmins() {
  return client.get('/admins')
}

// 添加管理员
export function addAdmin(userId) {
  return client.post('/admins', { user_id: userId })
}

// 移除管理员
export function removeAdmin(userId) {
  return client.delete('/admins', { data: { user_id: userId } })
}

// 维护模式状态
export function getMaintenance() {
  return client.get('/maintenance')
}

// 设置维护模式
export function setMaintenance(enabled) {
  return client.post('/maintenance', { enabled })
}

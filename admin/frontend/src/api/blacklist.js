import client from './client'

// 黑名单列表
export function getBlacklist(targetType) {
  return client.get('/blacklist', { params: { target_type: targetType } })
}

// 黑名单统计
export function getBlacklistStats() {
  return client.get('/blacklist/stats')
}

// 查询单条
export function getBlacklistEntry(targetId) {
  return client.get('/blacklist/entry', { params: { target_id: targetId } })
}

// 添加黑名单
export function addBlacklist(data) {
  return client.post('/blacklist', data)
}

// 移除黑名单
export function removeBlacklist(targetId) {
  return client.delete('/blacklist', { data: { target_id: targetId } })
}

// 清空黑名单
export function clearBlacklist(targetType) {
  return client.post('/blacklist/clear', { target_type: targetType || null })
}

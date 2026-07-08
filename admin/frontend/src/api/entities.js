import client from './client'

// 群组列表
export function getGroups(params) {
  return client.get('/groups', { params })
}

// 群详情
export function getGroupDetail(displayId) {
  return client.get(`/groups/${displayId}`)
}

// 用户列表
export function getUsers(params) {
  return client.get('/users', { params })
}

// 用户详情
export function getUserDetail(displayId) {
  return client.get(`/users/${displayId}`)
}

import client from './client'

// 登录
export function login(username, password) {
  return client.post('/login', { username, password })
}

// 当前登录态信息
export function getAuthInfo() {
  return client.get('/auth/info')
}

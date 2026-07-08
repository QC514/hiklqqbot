import { defineStore } from 'pinia'
import { login as apiLogin, getAuthInfo } from '../api/auth'

// 认证 store：管理 token 与登录态
export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: localStorage.getItem('admin_token') || '',
    username: localStorage.getItem('admin_username') || ''
  }),
  getters: {
    isAuthed: (state) => !!state.token
  },
  actions: {
    async login(username, password) {
      const data = await apiLogin(username, password)
      this.token = data.token
      this.username = data.username
      localStorage.setItem('admin_token', data.token)
      localStorage.setItem('admin_username', data.username)
      return data
    },
    // 校验当前 token 是否仍有效
    async verify() {
      if (!this.token) return false
      try {
        await getAuthInfo()
        return true
      } catch {
        this.logout()
        return false
      }
    },
    logout() {
      this.token = ''
      this.username = ''
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_username')
    }
  }
})

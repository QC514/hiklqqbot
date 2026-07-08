import axios from 'axios'
import { ElMessage } from 'element-plus'
import router from '../router'

// 统一 axios 实例
// baseURL: /admin/api，与后端 APIRouter 前缀一致
const client = axios.create({
  baseURL: '/admin/api',
  timeout: 15000
})

// 请求拦截：自动带上 token
client.interceptors.request.use((config) => {
  const token = localStorage.getItem('admin_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// 响应拦截：统一处理 {code, data, msg} 结构
client.interceptors.response.use(
  (response) => {
    const body = response.data
    if (body && typeof body === 'object' && 'code' in body) {
      if (body.code === 0) {
        return body.data
      }
      // 业务错误
      ElMessage.error(body.msg || '请求失败')
      return Promise.reject(new Error(body.msg || '请求失败'))
    }
    return body
  },
  (error) => {
    const status = error.response?.status
    const body = error.response?.data
    const msg = body?.msg || error.message || '网络异常'

    if (status === 401) {
      // token 失效：清登录态，跳登录页
      localStorage.removeItem('admin_token')
      localStorage.removeItem('admin_username')
      if (router.currentRoute.value.name !== 'Login') {
        ElMessage.error('登录已失效，请重新登录')
        router.replace({ name: 'Login', query: { redirect: router.currentRoute.value.fullPath } })
      } else {
        ElMessage.error(msg)
      }
    } else if (status === 503) {
      ElMessage.error(msg || '服务不可用，请检查后台配置')
    } else {
      ElMessage.error(msg)
    }
    return Promise.reject(error)
  }
)

export default client

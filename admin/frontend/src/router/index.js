import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '../store/auth'

// 使用 hash 路由，避免后端 SPA fallback 与 /admin/api 路由冲突
const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { public: true, title: '登录' }
  },
  {
    path: '/',
    component: () => import('../layouts/AdminLayout.vue'),
    children: [
      { path: '', redirect: '/dashboard' },
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/Dashboard.vue'), meta: { title: '仪表盘', icon: 'Odometer' } },
      { path: 'stats', name: 'Stats', component: () => import('../views/Stats.vue'), meta: { title: '统计分析', icon: 'TrendCharts' } },
      { path: 'groups', name: 'Groups', component: () => import('../views/Groups.vue'), meta: { title: '群组管理', icon: 'ChatDotRound' } },
      { path: 'groups/:id', name: 'GroupDetail', component: () => import('../views/GroupDetail.vue'), meta: { title: '群组详情', hidden: true } },
      { path: 'users', name: 'Users', component: () => import('../views/Users.vue'), meta: { title: '用户管理', icon: 'User' } },
      { path: 'users/:id', name: 'UserDetail', component: () => import('../views/UserDetail.vue'), meta: { title: '用户详情', hidden: true } },
      { path: 'admins', name: 'Admins', component: () => import('../views/Admins.vue'), meta: { title: '管理员', icon: 'UserFilled' } },
      { path: 'blacklist', name: 'Blacklist', component: () => import('../views/Blacklist.vue'), meta: { title: '黑名单', icon: 'CircleClose' } },
      { path: 'maintenance', name: 'Maintenance', component: () => import('../views/Maintenance.vue'), meta: { title: '维护模式', icon: 'Tools' } },
      { path: 'plugins', name: 'Plugins', component: () => import('../views/Plugins.vue'), meta: { title: '插件管理', icon: 'Box' } },
      { path: 'messaging', name: 'Messaging', component: () => import('../views/Messaging.vue'), meta: { title: '消息测试', icon: 'Promotion' } },
      { path: 'menu-config', name: 'MenuConfig', component: () => import('../views/MenuConfig.vue'), meta: { title: '菜单配置', icon: 'Document' } },
      { path: 'system', name: 'System', component: () => import('../views/System.vue'), meta: { title: '系统信息', icon: 'Setting' } }
    ]
  }
]

const router = createRouter({
  history: createWebHashHistory(),
  routes
})

// 路由守卫：未登录跳转登录页
router.beforeEach((to) => {
  const auth = useAuthStore()
  document.title = to.meta.title ? `${to.meta.title} - HiklQQBot 管理后台` : 'HiklQQBot 管理后台'
  if (!to.meta.public && !auth.token) {
    return { name: 'Login', query: { redirect: to.fullPath } }
  }
  if (to.name === 'Login' && auth.token) {
    return { name: 'Dashboard' }
  }
})

export default router

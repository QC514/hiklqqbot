<template>
  <el-container class="admin-layout">
    <!-- 侧边栏 -->
    <el-aside :width="collapsed ? '64px' : '220px'" class="sidebar">
      <div class="logo">
        <span v-if="!collapsed" class="logo-text">HiklQQBot</span>
        <span v-else class="logo-mini">H</span>
      </div>
      <el-menu
        :default-active="activeMenu"
        :collapse="collapsed"
        :collapse-transition="false"
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
        router
      >
        <template v-for="route in menuRoutes" :key="route.path">
          <el-menu-item :index="`/${route.path}`">
            <el-icon><component :is="route.meta.icon" /></el-icon>
            <template #title>{{ route.meta.title }}</template>
          </el-menu-item>
        </template>
      </el-menu>
    </el-aside>

    <el-container>
      <!-- 顶栏 -->
      <el-header class="header">
        <div class="header-left">
          <el-icon class="collapse-btn" @click="collapsed = !collapsed">
            <Fold v-if="!collapsed" />
            <Expand v-else />
          </el-icon>
          <el-breadcrumb separator="/">
            <el-breadcrumb-item :to="{ path: '/dashboard' }">首页</el-breadcrumb-item>
            <el-breadcrumb-item>{{ currentTitle }}</el-breadcrumb-item>
          </el-breadcrumb>
        </div>
        <div class="header-right">
          <el-tag v-if="maintenance" type="warning" effect="dark" class="maintenance-badge">
            维护模式已开启
          </el-tag>
          <el-dropdown @command="onCommand">
            <span class="user-info">
              <el-icon><UserFilled /></el-icon>
              <span class="username">{{ auth.username || 'admin' }}</span>
              <el-icon><ArrowDown /></el-icon>
            </span>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="system">系统信息</el-dropdown-item>
                <el-dropdown-item command="logout" divided>退出登录</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </el-header>

      <!-- 主体内容 -->
      <el-main class="main">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </el-main>
    </el-container>
  </el-container>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessageBox, ElMessage } from 'element-plus'
import { useAuthStore } from '../store/auth'
import { getMaintenance } from '../api/admin'
import router from '../router'

const route = useRoute()
const routerInstance = useRouter()
const auth = useAuthStore()

const collapsed = ref(false)
const maintenance = ref(false)

// 从路由表里取需要在侧边栏显示的菜单（隐藏的 not hidden）
const menuRoutes = computed(() => {
  const root = router.options.routes.find((r) => r.path === '/')
  return (root?.children || []).filter((r) => !r.meta?.hidden)
})

const activeMenu = computed(() => {
  // 详情页高亮到列表页
  if (route.path.startsWith('/groups')) return '/groups'
  if (route.path.startsWith('/users')) return '/users'
  return route.path
})

const currentTitle = computed(() => route.meta.title || '')

async function loadMaintenance() {
  try {
    const data = await getMaintenance()
    maintenance.value = data.enabled
  } catch {
    // 忽略
  }
}

function onCommand(cmd) {
  if (cmd === 'logout') {
    ElMessageBox.confirm('确定要退出登录吗？', '提示', { type: 'warning' })
      .then(() => {
        auth.logout()
        ElMessage.success('已退出登录')
        routerInstance.replace({ name: 'Login' })
      })
      .catch(() => {})
  } else if (cmd === 'system') {
    routerInstance.push({ name: 'System' })
  }
}

// 轮询维护模式状态，保持顶栏徽标实时
let timer = null
onMounted(() => {
  loadMaintenance()
  timer = setInterval(loadMaintenance, 15000)
})
import { onBeforeUnmount } from 'vue'
onBeforeUnmount(() => {
  if (timer) clearInterval(timer)
})
</script>

<style scoped>
.admin-layout {
  height: 100vh;
}
.sidebar {
  background-color: #304156;
  transition: width 0.28s;
  overflow: hidden;
}
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  background-color: #2b3a4d;
}
.logo-text {
  font-size: 18px;
  font-weight: 600;
  letter-spacing: 1px;
}
.logo-mini {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
}
.sidebar :deep(.el-menu) {
  border-right: none;
}
.header {
  background-color: #fff;
  border-bottom: 1px solid #e6e6e6;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 16px;
}
.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}
.collapse-btn {
  font-size: 20px;
  cursor: pointer;
  color: #5a5e66;
}
.collapse-btn:hover {
  color: #409eff;
}
.header-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.user-info {
  display: flex;
  align-items: center;
  gap: 6px;
  cursor: pointer;
  color: #5a5e66;
}
.username {
  font-size: 14px;
}
.main {
  background-color: #f0f2f5;
  padding: 0;
  overflow-y: auto;
}
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>

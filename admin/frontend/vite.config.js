import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 管理后台前端构建配置
// base 设为 /admin/，与后端 StaticFiles 挂载路径一致
// 产物输出到上级 dist 目录，部署端无需 node 即可直接访问
export default defineConfig({
  plugins: [vue()],
  base: '/admin/',
  server: {
    port: 5173,
    // 开发时把 /admin/api 代理到后端 8081，方便本地调试
    proxy: {
      '/admin/api': {
        target: 'http://localhost:8081',
        changeOrigin: true
      }
    }
  },
  build: {
    outDir: '../dist',
    emptyOutDir: true,
    // 产物分包，避免单个 vendor 包过大
    rollupOptions: {
      output: {
        manualChunks: {
          vue: ['vue', 'vue-router', 'pinia'],
          element: ['element-plus'],
          echarts: ['echarts', 'vue-echarts']
        }
      }
    }
  }
})

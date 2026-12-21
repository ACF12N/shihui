import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// 开发代理到本地 FastAPI；生产构建由 nginx 反代 /api
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    allowedHosts: true, // 允许 trycloudflare.com 等公网域名访问（Vite 默认拒绝外域 Host）
    proxy: {
      '/api': { target: 'http://localhost:8000', changeOrigin: true },
      '/uploads': { target: 'http://localhost:8000', changeOrigin: true },
    },
  },
})

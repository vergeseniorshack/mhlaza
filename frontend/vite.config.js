// 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
  plugins: [vue()],
  server: {
    host: true,
    port: 26002,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:26001',
        changeOrigin: true,
      },
    },
  },
  // 生产构建后 `vite preview` 同样把 /api 反代到后端
  preview: {
    host: true,
    port: 26002,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:26001',
        changeOrigin: true,
      },
    },
  },
})
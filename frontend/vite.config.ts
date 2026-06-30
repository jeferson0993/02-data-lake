import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [tailwindcss()],
  base: process.env.BASE_PATH || '/',
  server: {
    host: '0.0.0.0',
    port: 5173,
    proxy: {
      '/api/lake': {
        target: 'http://api-data-lake:8000',
        changeOrigin: true,
      },
    },
  },
})

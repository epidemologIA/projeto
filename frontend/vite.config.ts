import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    proxy: {
      // Em desenvolvimento, encaminha /api para o backend Flask (docker compose up api)
      '/api': process.env.VITE_API_PROXY ?? 'http://localhost:8000',
    },
  },
})

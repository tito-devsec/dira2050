import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  // /api goes to the Sauti 2050 backend (the Dira2050 chatbot); set VITE_DIRA_API_URL for a deployed site.
  server: { port: 5173, proxy: { '/api': 'http://127.0.0.1:8000' } },
  preview: { proxy: { '/api': 'http://127.0.0.1:8000' } },
})

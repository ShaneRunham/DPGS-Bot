import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Served by the bot (hqv2.py) at /v2/ until launch.
export default defineConfig({
  base: '/v2/',
  plugins: [react(), tailwindcss()],
})

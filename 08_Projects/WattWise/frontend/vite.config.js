import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  // One .env file for the whole project, one folder up.
  envDir: '..',
  plugins: [react(), tailwindcss()],
  // The API only accepts this origin (CORS_ORIGINS), so never move to another port.
  server: { port: 5173, strictPort: true },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.js',
    // The end-to-end tests in e2e/ are run by Playwright instead.
    include: ['src/**/*.test.{js,jsx}'],
  },
})

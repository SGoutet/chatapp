import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  test: {
    globals: true,
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    // Run tests without worker threads to avoid MessagePort incompatibilities
    // when running under Bun on Windows in this environment.
    threads: false,
  },
})


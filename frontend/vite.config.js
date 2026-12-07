import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// /api ile başlayan istekler backend'e (FastAPI, 8000 portu) yönlendirilir. API_HEDEF: Playwright kontrolü
// kendi backend'ini başka portta çalıştırır (geliştirme sunucularınıza karışmasın).
// test: Vitest (ADR-026, K13). jsdom tarayıcıyı taklit eder; 3B (WebGL) jsdom'da çizilemez, elle kontrol edilir.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { '/api': process.env.API_HEDEF ?? 'http://127.0.0.1:8000' } },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/kurulum.js'],
    include: ['src/**/*.test.{js,jsx}'],     // e2e/ Playwright'ındır, Vitest'e girmez
    css: { modules: { classNameStrategy: 'non-scoped' } },
  },
})

// Playwright: tarayıcıda uçtan uca kontroller (ADR-026 K13; ilk adım: ekran genişliği kontrolü, 7 Aralık).
// Kendi sunucularını başlatır: backend 8001 (DEPO_TURU=csv: data/ CSV'leri, salt okunur, veritabanına dokunmaz)
// ve Vite 5174 (API_HEDEF ile 8001'e yönlenir). Geliştirme sunucularınız (8000, 5173) açık olsa da çakışmaz.
import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  outputDir: './test-sonuclari/playwright',
  timeout: 60_000,
  workers: 1,
  reporter: [['list']],
  use: { baseURL: 'http://127.0.0.1:5174', browserName: 'chromium' },
  webServer: [
    {
      command: '.venv/bin/uvicorn backend.app.main:app --port 8001',
      cwd: '..',
      env: { DEPO_TURU: 'csv' },
      url: 'http://127.0.0.1:8001/api/saglik',
      reuseExistingServer: false,
      timeout: 60_000,
    },
    {
      command: 'npx vite --port 5174 --strictPort',
      env: { API_HEDEF: 'http://127.0.0.1:8001' },
      url: 'http://127.0.0.1:5174',
      reuseExistingServer: false,
      timeout: 60_000,
    },
  ],
})

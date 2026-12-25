// Playwright: tarayıcıda uçtan uca kontroller (ADR-026 K13).
// İki proje, her biri kendi sunucularıyla (geliştirme sunucularınız 8000/5173 açık olsa da çakışmaz):
//   okuma : backend 8001 (DEPO_TURU=csv: data/ CSV'leri, salt okunur, veritabanına dokunmaz) + Vite 5174
//           → genislik.spec.js (Katalog, Analiz dahil), mantiksal.spec.js, uyarilar.spec.js, bildirim.spec.js,
//             analiz.spec.js
//   yazma : backend 8002 (DEPO_TURU=sql: geliştirme veritabanı) + Vite 5175 → yazma.spec.js, harita_yazma.spec.js,
//           katalog_yazma.spec.js, simulasyon.spec.js, osm_3b.spec.js ve eslesme.spec.js (firat-osm; yazmazlar)
//           YALNIZ firat-deneme kampüsüne yazar (K10); asıl firat'a dokunmaz ve sonunda bunu denetler.
//           Docker kapalıysa ya da firat-deneme yoksa atlanır. KORUNAN_KAMPUSLER=firat açıkça verilir (ADR-031):
//           .env'de ne yazarsa yazsın asıl firat'a yazma 403 döner; korunan kampüs testi buna dayanır.
import { defineConfig } from '@playwright/test'

const sunucu = (port, depo) => ({
  command: `.venv/bin/uvicorn backend.app.main:app --port ${port}`,
  cwd: '..', env: { DEPO_TURU: depo, KORUNAN_KAMPUSLER: 'firat', DENEME_KAMPUSU: 'firat-deneme' }, url: `http://127.0.0.1:${port}/api/saglik`, reuseExistingServer: false, timeout: 60_000,
})
const vite = (port, api) => ({
  command: `npx vite --host 127.0.0.1 --port ${port} --strictPort`, env: { API_HEDEF: api }, url: `http://127.0.0.1:${port}`,
  reuseExistingServer: false, timeout: 60_000,
})

export default defineConfig({
  testDir: './e2e',
  outputDir: './test-sonuclari/playwright',
  timeout: 60_000,
  workers: 1,
  reporter: [['list']],
  use: { browserName: 'chromium', actionTimeout: 10_000 },
  projects: [
    { name: 'okuma', testIgnore: /(yazma|simulasyon|osm_3b|eslesme|kablo_gorunumu)\.spec\.js/, use: { baseURL: 'http://127.0.0.1:5174' } },
    // SQL sunucusu: yazma testi (firat-deneme) ve simülasyon testi (korunan firat; yazmaz, 403 almadığını gösterir)
    { name: 'yazma', testMatch: /(yazma|simulasyon|osm_3b|eslesme|kablo_gorunumu)\.spec\.js/, use: { baseURL: 'http://127.0.0.1:5175' } },
  ],
  webServer: [
    sunucu(8001, 'csv'), vite(5174, 'http://127.0.0.1:8001'),
    sunucu(8002, 'sql'), vite(5175, 'http://127.0.0.1:8002'),
  ],
})

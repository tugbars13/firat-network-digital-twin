// Harita etiketleri (24 Aralık): her zaman binanın adı, kod yalnız panelde. Okuma projesi (CSV, Fırat). 3B etiketleri canvas
// içindedir, DOM'dan okunamaz; aynı fonksiyonu kullanırlar (alan/bina_adi.js: binaEtiketi, Vitest).
import { test, expect } from '@playwright/test'

test('Harita: etiketler ad gösterir, kod yalnız panelde', async ({ page, request }) => {
  const binalar = await (await request.get('/api/kampusler/firat/binalar')).json()
  await page.goto('/firat/harita?secili=VET')
  const etiketler = page.locator('.leaflet-tooltip.etiket')
  await expect(etiketler).toHaveCount(binalar.length)
  const metinler = await etiketler.allInnerTexts()
  expect(metinler).toContain('Veteriner Fakültesi')
  expect(metinler.filter((m) => binalar.some((b) => b.kod === m.trim()))).toEqual([])
  await expect(page.getByText(/\bVET\b/).first()).toBeVisible()            // kod panelde
})

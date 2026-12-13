// 3B sahnesi, Fırat (okuma projesi, CSV): bölge düğmeleri kalır, zemin kare (sınır yok), etiketler binanın üstünde;
// çakışan etiket itilmez, gizlenir; seçili binanın etiketi her zaman görünür. Canvas içi DOM'da olmadığı için
// sahne kabının data-zemin ve data-gorunur-etiketler niteliklerinden okunur (Sahne3B.jsx, Etiketler.jsx).
import { expect, test } from '@playwright/test'

const gorunurler = async (page) => ((await page.locator('.harita[data-zemin]').getAttribute('data-gorunur-etiketler')) ?? '')
  .split(',').filter(Boolean)

test('Fırat 3B: bölge düğmeleri, kare zemin, etiketler; seçili bina etiketi görünür', async ({ page, request }) => {
  const binalar = await (await request.get('http://127.0.0.1:8001/api/kampusler/firat/binalar')).json()
  const kodlar = binalar.map((b) => b.kod)
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/3b')
  await expect(page.locator('.bolge-kameralari button')).toHaveText(['Doğu', 'Orta', 'Batı', 'Tüm kampüs'])
  const kap = page.locator('.harita[data-zemin]')
  await expect(kap).toHaveAttribute('data-zemin', 'kare')

  await page.locator('.bolge-kameralari button', { hasText: 'Tüm kampüs' }).click()
  await expect.poll(async () => (await gorunurler(page)).length, { timeout: 15000 }).toBeGreaterThan(10)
  const uzak = await gorunurler(page)
  expect(uzak.every((k) => kodlar.includes(k))).toBe(true)
  expect(uzak).toContain('BIDB')

  await page.goto('/firat/3b?secili=AKM')                 // MUH'un hemen yanında: seçilince etiketi kesin görünür
  await expect.poll(async () => gorunurler(page), { timeout: 15000 }).toContain('AKM')
})

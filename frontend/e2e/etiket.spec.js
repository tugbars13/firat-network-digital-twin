// Harita etiketleri, Fırat (okuma projesi, CSV): kısa ad (ADR-045), kod yalnız panelde; tam ad üzerine gelince ve panelde.
// 3B aynı kuralı kullanır (alan/etiket_yerlesimi.js, alan/bina_adi.js); e2e'si sahne3b.spec.js ve osm_3b.spec.js.
import { test, expect } from '@playwright/test'
import { OMURGA, kodlari, kutular2B, ustUste } from './etiketler.js'

test('Harita: genel görünümde yalnız seviye 1, üst üste binme yok; ad kısa, tam ad ipucunda', async ({ page, request }) => {
  const binalar = await (await request.get('/api/kampusler/firat/binalar')).json()
  const seviye = Object.fromEntries(binalar.map((b) => [b.kod, b.etiket_seviyesi]))
  await page.goto('/firat/harita')
  await expect.poll(async () => (await kutular2B(page)).length).toBeGreaterThan(5)
  const k = await kutular2B(page)
  expect(kodlari(k)).toEqual(expect.arrayContaining(OMURGA))
  expect(kodlari(k).filter((x) => seviye[x] !== 1)).toEqual([])
  expect(ustUste(k)).toEqual([])
  const metinler = await page.locator('.bina-etiketi').allTextContents()
  expect(metinler).toContain('Bilgi İşlem Daire Başkanlığı')                 // "(veri merkezi)" eki düşer
  expect(metinler.filter((m) => binalar.some((b) => b.kod === m.trim()))).toEqual([])
  await page.locator('path.bina-BIDB').hover({ force: true })
  await expect(page.locator('.bina-ipucu')).toHaveText('Bilgi İşlem Daire Başkanlığı (veri merkezi)')
})

test('Harita: seçili bina seviyesi ne olursa olsun etiketli; kod panelde', async ({ page }) => {
  await page.goto('/firat/harita?secili=YEM')                                // sosyal, seviye 3
  await expect(page.locator('.bina-etiketi.secili.gorunur')).toHaveText('Merkez Yemekhane')
  expect(ustUste(await kutular2B(page))).toEqual([])
  await expect(page.getByText(/\bYEM\b/).first()).toBeVisible()
})

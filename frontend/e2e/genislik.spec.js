// Ekran genişliği kontrolü: yaygın genişliklerin hiçbirinde sayfa yatay kaymamalı (7 Aralık elle kontrol bulgusu).
// Ölçüt: document.documentElement.scrollWidth <= window.innerWidth; ayrıca üst çubuktaki her öğe ekranın içinde.
// Her genişlikte Harita ve 3B'nin ekran görüntüsü test-sonuclari/ klasörüne kaydedilir (depoya girmez).
import { expect, test } from '@playwright/test'

const GENISLIKLER = [
  { w: 1024, h: 768, ad: 'desteklenen en küçük' },
  { w: 1280, h: 800, ad: 'projektör' },
  { w: 1366, h: 768, ad: 'en yaygın laptop' },
  { w: 1440, h: 900, ad: 'laptop' },
  { w: 1920, h: 1080, ad: 'masaüstü' },
]

async function tasmaYok(page) {
  const olcum = await page.evaluate(() => {
    const ic = window.innerWidth
    const disarida = [...document.querySelectorAll('header *')]
      .filter((e) => e.getClientRects().length && getComputedStyle(e).visibility !== 'hidden')
      .filter((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && (r.right > ic + 0.5 || r.left < -0.5) })
      .map((e) => e.getAttribute('aria-label') || e.textContent.trim().slice(0, 30))
    return { scrollWidth: document.documentElement.scrollWidth, innerWidth: ic, disarida }
  })
  expect(olcum.scrollWidth, `sayfa yatay kayıyor (${olcum.scrollWidth} > ${olcum.innerWidth})`).toBeLessThanOrEqual(olcum.innerWidth)
  expect(olcum.disarida, 'üst çubukta ekran dışına taşan öğe').toEqual([])
}

for (const g of GENISLIKLER) {
  test(`${g.w} px (${g.ad}): yatay kaydırma yok`, async ({ page }) => {
    await page.setViewportSize({ width: g.w, height: g.h })

    await page.goto('/firat/harita')
    await expect(page.getByLabel('SPOF: 25')).toBeVisible()
    await expect(page.locator('.leaflet-container')).toBeVisible()
    await page.waitForTimeout(800)                                   // karolar ve işaretçiler yerleşsin
    await tasmaYok(page)
    await page.screenshot({ path: `test-sonuclari/${g.w}-harita.png` })

    await page.goto('/firat/mantiksal')
    await expect(page.locator('.react-flow__node[data-id="grup:MUH"]')).toBeVisible()
    await page.waitForTimeout(400)
    await tasmaYok(page)
    await page.screenshot({ path: `test-sonuclari/${g.w}-mantiksal.png` })

    await page.goto('/firat/3b')
    await expect(page.getByLabel('SPOF: 25')).toBeVisible()
    await expect(page.locator('canvas')).toBeVisible()
    await page.waitForTimeout(2500)                                  // 3B sahne ve kamera uçuşu
    await tasmaYok(page)
    await page.screenshot({ path: `test-sonuclari/${g.w}-3b.png` })

    if (g.w === 1920) {
      // Orta bölge: etiketlerin yoğun olduğu yer (boş etiket kutusu bulgusu, IIBF ve SPB çevresi)
      await page.getByRole('button', { name: 'Orta', exact: true }).click()
      await page.waitForTimeout(2500)
      await page.screenshot({ path: 'test-sonuclari/1920-3b-orta.png' })
      // Yan panel kapatılınca görünüm genişler, sayfa yine kaymaz
      await page.getByRole('button', { name: 'Yan paneli kapat' }).click()
      await tasmaYok(page)
    }
  })
}

test('1024 px altında bozulmaz; en az 1024 px bilgisi görünür', async ({ page }) => {
  await page.setViewportSize({ width: 800, height: 700 })
  await page.goto('/firat/harita')
  await expect(page.getByText('en az 1024 px')).toBeVisible()
  await expect(page.locator('.leaflet-container')).toBeVisible()
  await page.waitForTimeout(800)                                     // yakınlaştırma animasyonu bitsin
  await tasmaYok(page)
  await page.screenshot({ path: 'test-sonuclari/800-harita.png' })
})

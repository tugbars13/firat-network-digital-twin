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

    // Analiz (P8b): kartlar, SVG grafiği (genişliğe göre ölçeklenir) ve N-1 tablosu sayfayı yana kaydırmaz
    await page.goto('/firat/analiz')
    await expect(page.getByTestId('oran-cubugu')).toHaveCount(19)
    await expect(page.getByTestId('n1-satiri')).toHaveCount(7)
    await tasmaYok(page)
    await page.screenshot({ path: `test-sonuclari/${g.w}-analiz.png`, fullPage: true })

    // Katalog (P7b): kart ızgarası ve kablo tablosu dar ekranda da sayfayı kaydırmaz (tablo kendi kutusunda kayar)
    await page.goto('/firat/katalog')
    await expect(page.getByTestId('model-karti')).toHaveCount(5)
    await expect(page.getByRole('button', { name: '+ Yeni model' })).toBeDisabled()       // CSV: salt okunur
    await tasmaYok(page)
    await page.screenshot({ path: `test-sonuclari/${g.w}-katalog.png`, fullPage: true })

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

// Bildirimler (P6b): sağ paneli, harita lejantını, OSM atfını ve görünümün köşe araçlarını örtmemeli.
// Bildirim gerçek bir yoldan çıkarılır: senaryo ucu 400 döndürülür (simülasyon hatası bildirimi); hiçbir şey yazılmaz.
// OSM karoları dış sunucudan istenmez (boş yanıt); atıf katman açıkken yine görünür.
async function cakisanlar(page, secler) {
  return page.evaluate((secler) => {
    const kutular = [...document.querySelectorAll('[data-testid="bildirim"]')].map((e) => e.getBoundingClientRect())
    const kesisir = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom
    const sonuc = []
    for (const q of secler) {
      for (const e of document.querySelectorAll(q)) {
        const r = e.getBoundingClientRect()
        if (r.width && r.height && kutular.some((k) => kesisir(k, r))) sonuc.push(q)
      }
    }
    return { bildirim: kutular.length, sonuc }
  }, secler)
}

for (const g of GENISLIKLER) {
  test(`${g.w} px: bildirimler sağ paneli, lejantı ve atfı örtmez`, async ({ page }) => {
    await page.setViewportSize({ width: g.w, height: g.h })
    await page.route('**/api/kampusler/firat/senaryo', (r) => r.fulfill({ status: 400, json: { detail: 'Test: senaryo hesaplanamadı' } }))
    await page.route('https://tile.openstreetmap.org/**', (r) => r.fulfill({ status: 204, body: '' }))

    await page.goto('/firat/harita?secili=MUH')
    const panel = page.locator('aside')
    await panel.getByRole('button', { name: 'Arızalı yap' }).first().click()
    await page.getByRole('button', { name: /OSM zemini/ }).click()
    await expect(page.locator('.leaflet-control-attribution')).toContainText('OpenStreetMap')
    await expect(page.getByTestId('bildirim').first()).toBeVisible()
    const harita = await cakisanlar(page, ['aside', 'header', '.lejant', '.leaflet-control-attribution', '.harita-araclari', '.harita-seridi'])
    expect(harita.bildirim).toBeGreaterThan(0)
    expect(harita.sonuc, 'Harita: bildirimin örttüğü öğeler').toEqual([])
    await page.screenshot({ path: `test-sonuclari/${g.w}-bildirim-harita.png` })
    await page.getByRole('button', { name: /OSM zemini/ }).click()           // tercih tarayıcıda kalmasın

    await page.goto('/firat/mantiksal?secili=MUH-DS01')
    await page.getByRole('complementary', { name: 'Seçili öğe' }).getByRole('button', { name: 'Arıza simüle et' }).click()
    await expect(page.getByTestId('bildirim').first()).toBeVisible()
    const mantiksal = await cakisanlar(page, ['aside', 'header', '.react-flow__panel', '.react-flow__controls', '.react-flow__minimap'])
    expect(mantiksal.sonuc, 'Mantıksal: bildirimin örttüğü öğeler').toEqual([])
    await page.screenshot({ path: `test-sonuclari/${g.w}-bildirim-mantiksal.png` })
    // ✕ klavyeyle: odaklan, Enter → bildirim kapanır
    const once = await page.getByTestId('bildirim').count()
    await page.getByTestId('bildirim').first().getByRole('button', { name: /Bildirimi kapat/ }).focus()
    await page.keyboard.press('Enter')
    await expect(page.getByTestId('bildirim')).toHaveCount(once - 1)
  })
}

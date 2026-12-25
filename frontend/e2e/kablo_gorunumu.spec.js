// Kablo görünümü (ADR-041, ADR-042): firat-osm (SQL, salt okuma; hiçbir şey yazılmaz). Harita: yalnız 15 ağ binası etiketli, hatlar
// güzergâhlı ve nötr renkte, seçilince tür renginde, yedek kesikli; bina seçilince bina içi kablolar; simülasyonda kırmızı ve parlak yedek.
import { expect, test } from '@playwright/test'
import { KEMER_NOTU, KILIF_NOTU, KILIF_RENGI, KOPUK_RENGI, NOTR_RENK, PARLAK_RENGI } from '../src/alan/kablo_renkleri.js'

import { ortakKanallar } from '../src/alan/kablo_yolu.js'
import { omurgaHatlari } from '../src/alan/kampus_turetme.js'

const OS2 = KILIF_RENGI['tek-modlu']

// Görünen etiketlerden kesişen çiftler (metin olarak)
const ustUsteBinen = (page) => page.evaluate(() => {
  const l = [...document.querySelectorAll('.leaflet-tooltip.etiket.kalici')].filter((e) => getComputedStyle(e).visibility !== 'hidden')
    .map((e) => ({ ad: e.textContent, k: e.getBoundingClientRect() }))
  return l.flatMap((a, i) => l.slice(i + 1).filter((b) => a.k.left < b.k.right && b.k.left < a.k.right && a.k.top < b.k.bottom && b.k.top < a.k.bottom)
    .map((b) => `${a.ad} × ${b.ad}`))
})

// Harita kenarında yarım kalan görünür etiketler
const kesilen = (page) => page.evaluate(() => {
  const h = document.querySelector('.leaflet-container').getBoundingClientRect()
  return [...document.querySelectorAll('.leaflet-tooltip.etiket.kalici')].filter((e) => getComputedStyle(e).visibility !== 'hidden')
    .filter((e) => { const k = e.getBoundingClientRect(); return k.left < h.left || k.right > h.right || k.top < h.top || k.bottom > h.bottom })
    .map((e) => e.textContent)
})

test.beforeEach(async ({ request }) => {
  const r = await request.get('/api/kampusler/firat-osm/baglantilar')
  test.skip(!r.ok(), 'firat-osm yok')
  test.skip(!(await r.json()).some((h) => h.guzergah), 'firat-osm hatlarında güzergâh yok')
})

test('Harita: sade görünüm, açıklama kapalı, yakınlaşınca ikincil etiketler', async ({ page, request }) => {
  const binalar = await (await request.get('/api/kampusler/firat-osm/binalar')).json()
  await page.goto('/firat-osm/harita')
  await expect(page.locator('path.kablo').first()).toBeVisible()
  const renkler = await page.locator('path.kablo').evaluateAll((l) => [...new Set(l.map((e) => e.getAttribute('stroke')))])
  expect(renkler).toEqual([NOTR_RENK])                                                          // varsayılan nötr
  expect(await page.locator('path.kablo[stroke-dasharray]').count()).toBeGreaterThan(0)       // yedek kesikli
  await expect(page.locator('path.kablo-ici')).toHaveCount(0)                                 // bina içi gizli
  expect(await page.locator('path.rogar-isareti').count()).toBeGreaterThan(0)
  await expect(page.locator('.leaflet-tooltip.etiket')).toHaveCount(binalar.filter((b) => b.ag_kapsaminda && !b.hizmet_binasi).length)
  await expect.poll(() => kesilen(page)).toEqual([])
  await expect.poll(() => ustUsteBinen(page)).toEqual([])                                       // ağ adlarının hepsi okunur (ADR-043)
  await expect(page.locator('.lejant-kablo')).toBeHidden()
  await page.locator('.lejant summary').click()
  await expect(page.locator('.lejant-kablo')).toContainText(KILIF_NOTU)
  await page.locator('.lejant summary').click()
  await expect.poll(async () => {                                                            // açılış yakınlığı ekran boyuna bağlı
    const n = await page.locator('.leaflet-tooltip.etiket.ikincil').count()
    if (!n) await page.locator('.leaflet-control-zoom-in').click()
    return n
  }, { intervals: [600] }).toBeGreaterThan(0)
  await page.waitForTimeout(600)
  expect(await ustUsteBinen(page)).toEqual([])
  expect(await kesilen(page)).toEqual([])
  await expect(page.locator('.leaflet-tooltip', { hasText: 'Adsız yapı' })).toHaveCount(0)
})

test('Harita: seçili binanın kabloları görünür ve parlar; hareket azaltılınca parlama sabit', async ({ page }) => {
  await page.goto('/firat-osm/harita?secili=KUT')
  await expect(page.locator('path.kablo-hale').first()).toBeAttached()
  await expect(page.locator('path.kablo-secili').first()).toHaveAttribute('stroke', OS2)       // tür rengi yalnız seçilince
  const ic = page.locator('path.kablo-ici')
  await expect(ic.first()).toBeAttached()
  const renkler = await ic.evaluateAll((l) => [...new Set(l.map((e) => e.getAttribute('stroke')))].sort())
  expect(renkler).toEqual([KILIF_RENGI['cok-modlu'], KILIF_RENGI.bakir].sort())
  const animasyon = () => page.locator('path.kablo-hale').first().evaluate((e) => getComputedStyle(e).animationName)
  expect(await animasyon()).toBe('kablo-parlama')
  await page.emulateMedia({ reducedMotion: 'reduce' })
  expect(await animasyon()).toBe('none')
})

test('Simülasyon: kopan hat kırmızı, trafiğin geçtiği yedek parlak', async ({ page }) => {
  await page.goto('/firat-osm/harita')
  await page.getByRole('button', { name: /TEK-DS01/ }).click()
  await expect(page.locator('path.kablo-kopuk').first()).toHaveAttribute('stroke', KOPUK_RENGI)
  await expect(page.locator('path.kablo-parlak').first()).toHaveAttribute('stroke', PARLAK_RENGI)
  await expect(page.locator('path.kablo-hale').first()).toBeAttached()
})

test('3B: kemerler, gece varsayılan, açıklama kapalı; fiziksel güzergâh ortak metreyi gösterir', async ({ page, request }) => {
  const hatlar = await (await request.get('/api/kampusler/firat-osm/baglantilar')).json()
  await page.goto('/firat-osm/3b')
  const kap = page.locator('.harita[data-ilk-kare]')
  await expect(kap).toBeVisible({ timeout: 30_000 })
  await expect(kap).toHaveAttribute('data-gece', 'true')
  await expect(kap).toHaveAttribute('data-kemer', String(hatlar.filter((h) => h.guzergah).length))                 // yalnız binalar arası hatlar
  const [m, t] = [await page.locator('.bolge-kameralari').boundingBox(), await kap.locator('canvas').first().boundingBox()]
  expect(m.y + m.height).toBeLessThanOrEqual(t.y + 0.5)                 // bölge düğmeleri sahnenin dışında
  await expect(page.locator('.atif-3b')).toContainText('© OpenStreetMap')
  await expect(page.locator('.lejant-kablo')).toBeHidden()
  await expect(page.locator('.lejant-kablo')).toContainText(KEMER_NOTU)
  await page.getByRole('button', { name: /Gündüz/ }).click()
  await expect(kap).toHaveAttribute('data-gece', 'false')

  await page.goto('/firat-osm/3b?secili=MUH')
  await expect(kap).not.toHaveAttribute('data-ortak-kanal')
  await page.getByRole('button', { name: 'Fiziksel güzergahı göster' }).click()
  await expect(kap).toHaveAttribute('data-ortak-kanal', /^MUH-DS01:\d+$/)
  await page.getByRole('button', { name: 'Fiziksel güzergahı gizle' }).click()
  await expect(kap).not.toHaveAttribute('data-ortak-kanal')
})

// Ortak metre arayüzde de hesaplanır (kırmızı gölge için geometri gerekir): backend'in kural 18 uyarılarıyla birebir aynı olmalı
test('ortak kanal metresi backend uyarılarıyla aynı', async ({ request }) => {
  const al = async (yol) => (await request.get(`/api/kampusler/firat-osm/${yol}`)).json()
  const [binalar, cihazlar, baglantilar, uyarilar] = await Promise.all(['binalar', 'cihazlar', 'baglantilar', 'uyarilar'].map(al))
  const hatlar = omurgaHatlari(binalar, cihazlar, baglantilar).filter((h) => h.guzergah).map((hat) => ({ hat, yol: hat.guzergah }))
  const bizim = ortakKanallar(hatlar).map((o) => `${o.anahtar} ${o.metre}`).sort()
  const backend = JSON.stringify(uyarilar).matchAll(/"mesaj":"([^":]+): birincil \([^)]*\) ve yedek \([^)]*\) hat ([\d.]+) m aynı/g)
  const beklenen = [...backend].map((x) => `${x[1]} ${x[2].replaceAll('.', '')}`).sort()
  expect(beklenen.length).toBeGreaterThan(0)
  expect(bizim).toEqual(beklenen)
})

test('Konut binası (ADR-044 ek 1): bağlı, kendi IP bloğunda; panelde "Konut ağı (ayrı VLAN)", akademik binada yazmaz', async ({ page }) => {
  const oku = (yol) => page.request.get(`/api/kampusler/firat-osm/${yol}`).then((r) => r.json())
  const [binalar, cihazlar] = [await oku('binalar'), await oku('cihazlar')]
  const konut = binalar.filter((b) => b.ag_bolumu)
  expect(konut.map((b) => b.ad).sort()).toEqual(['Lojman', 'Rektörlük Konutu', 'Rektörlük Lojmanları', 'Üniversite Mahallesi Lojmanları'].sort())
  const kodlar = new Set(konut.map((b) => b.kod))
  cihazlar.forEach((c) => expect(/^10\.[34]\./.test(c.yonetim_ip), c.kod).toBe(kodlar.has(c.bina)))
  const lojman = konut.find((b) => b.ad === 'Lojman').kod
  for (const yol of [`harita?secili=${lojman}`, `mantiksal?secili=${lojman}-AS01`]) {
    await page.goto(`/firat-osm/${yol}`)
    await expect(page.getByText('Konut ağı (ayrı VLAN)')).toBeVisible()
  }
  await page.goto('/firat-osm/harita?secili=MUH')
  await expect(page.getByText('Ağ kapsamı')).toBeVisible()
  await expect(page.getByText('Konut ağı (ayrı VLAN)')).toHaveCount(0)
})

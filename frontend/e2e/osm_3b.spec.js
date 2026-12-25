// 3B sahnesi, OSM'den aktarılan kampüs (firat-osm, SQL sunucusu 8002; hiçbir şey yazmaz). 13 Aralık düzeltmeleri:
//   - ağ bölgeleri (ADR-039) + "Tüm kampüs"; kapsam dışı yapılar için "Diğer" düğmesi yok
//   - zemin kampüs sınırı şeklinde (data-zemin="sinir"), dev kare değil
//   - yalnız adlı binaların etiketi; adsız yapı seçiliyken ve yakındayken de etiketsiz (ADR-038)
// firat-osm geliştirme veritabanında yoksa (içe aktarılmamışsa) ya da Docker kapalıysa atlanır.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const gorunurler = async (page) => ((await page.locator('.harita[data-zemin]').getAttribute('data-gorunur-etiketler')) ?? '')
  .split(',').filter(Boolean)
const adli = (ad) => ad !== 'Adsız yapı'

test('firat-osm 3B: ağ bölgeleri, sınır zemini, yalnız adlı binalar etiketli', async ({ page, request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): atlandı')
  const kampusler = await (await request.get(`${API}/kampusler`)).json()
  test.skip(!kampusler.some((k) => k.kod === 'firat-osm'), 'firat-osm içe aktarılmamış: atlandı')
  const binalar = await (await request.get(`${API}/kampusler/firat-osm/binalar`)).json()
  const adlilar = binalar.filter((b) => adli(b.ad)).map((b) => b.kod)
  const adsiz = binalar.find((b) => !adli(b.ad)).kod
  expect(adlilar.length).toBeGreaterThan(0)

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat-osm/3b')
  await expect(page.locator('.bolge-kameralari button')).toHaveText(['Doğu', 'Orta', 'Batı', 'Tüm kampüs'])
  await expect(page.locator('.harita[data-zemin]')).toHaveAttribute('data-zemin', 'sinir')
  await expect.poll(async () => (await gorunurler(page)).length, { timeout: 15000 }).toBeGreaterThan(0)
  const uzak = await gorunurler(page)
  expect(uzak.every((k) => adlilar.includes(k))).toBe(true)      // adsız bina uzaktan etiketlenmez

  expect(binalar.some((b) => /^Bina \d+$/.test(b.ad))).toBe(false)

  await page.goto(`/firat-osm/3b?secili=${adlilar[0]}`)            // yakınlaşınca seçilenin etiketi var, adsız komşuların yok
  await expect.poll(async () => gorunurler(page), { timeout: 15000 }).toContain(adlilar[0])
  expect((await gorunurler(page)).every((k) => adlilar.includes(k))).toBe(true)
  await page.goto(`/firat-osm/3b?secili=${adsiz}`)                 // adsız seçilince: panelde sistem kodu, sahnede etiket yok
  await expect(page.getByText(`sistem kodu ${adsiz}`)).toBeVisible()
  await page.waitForTimeout(1500)                                  // kamera uçuşu
  expect(await gorunurler(page)).not.toContain(adsiz)
})

// Seviye 2 (14 Aralık): zemini aktarılmış kampüste lejantta zemin sınıfları ve OSM atfı; Fırat'ta (zeminsiz) yok
test('firat-osm 3B zemini: lejantta sınıflar ve atıf; firat zeminsiz', async ({ page, request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): atlandı')
  const r = await request.get(`${API}/kampusler/firat-osm/zemin`)
  test.skip(r.status() !== 200, 'firat-osm zemini aktarılmamış: atlandı')
  const siniflar = new Set((await r.json()).features.map((f) => f.properties.sinif))
  expect(siniflar.has('yol')).toBe(true)

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat-osm/3b')
  await expect(page.locator('.lejant-zemin')).toContainText('Yol')
  await expect(page.locator('.lejant-kaynak')).toContainText('Zemin (yol, yeşil alan')
  await expect(page.locator('.lejant-kaynak')).toContainText('© OpenStreetMap katkıcıları (ODbL)')

  expect((await request.get(`${API}/kampusler/firat/zemin`)).status()).toBe(404)
  await page.goto('/firat/3b')
  await expect(page.locator('.lejant')).toBeVisible()
  await expect(page.locator('.lejant-zemin')).toHaveCount(0)
})

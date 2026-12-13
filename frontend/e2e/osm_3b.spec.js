// 3B sahnesi, OSM'den aktarılan kampüs (firat-osm, SQL sunucusu 8002; hiçbir şey yazmaz). 13 Aralık düzeltmeleri:
//   - bölgesi olmayan kampüste yalnız "Tüm kampüs" düğmesi
//   - zemin kampüs sınırı şeklinde (data-zemin="sinir"), dev kare değil
//   - uzaktan yalnız adlı binaların etiketi; seçince ve yakınlaşınca adsızlar da ("Bina 12")
// firat-osm geliştirme veritabanında yoksa (içe aktarılmamışsa) ya da Docker kapalıysa atlanır.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const gorunurler = async (page) => ((await page.locator('.harita[data-zemin]').getAttribute('data-gorunur-etiketler')) ?? '')
  .split(',').filter(Boolean)
const adli = (ad) => !/^Bina \d+$/.test(ad.trim())

test('firat-osm 3B: yalnız Tüm kampüs, sınır zemini, uzakta yalnız adlı binalar etiketli', async ({ page, request }) => {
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
  await expect(page.locator('.bolge-kameralari button')).toHaveText(['Tüm kampüs'])
  await expect(page.locator('.harita[data-zemin]')).toHaveAttribute('data-zemin', 'sinir')
  await expect.poll(async () => (await gorunurler(page)).length, { timeout: 15000 }).toBeGreaterThan(0)
  const uzak = await gorunurler(page)
  expect(uzak.every((k) => adlilar.includes(k))).toBe(true)      // adsız bina uzaktan etiketlenmez

  await page.goto(`/firat-osm/3b?secili=${adsiz}`)                 // seçilen adsız binanın etiketi görünür ...
  await expect.poll(async () => gorunurler(page), { timeout: 15000 }).toContain(adsiz)
  await page.goto(`/firat-osm/3b?secili=${adlilar[0]}`)            // ... yakınlaşınca komşu adsızlar da
  await expect.poll(async () => (await gorunurler(page)).filter((k) => !adlilar.includes(k)).length,
    { timeout: 15000 }).toBeGreaterThan(0)
})

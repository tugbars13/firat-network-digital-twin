// Bina adı onay ekranı (ADR-038), firat-osm Harita'sında. Gerçek veriye YAZMAZ: eşleşme durumu ve kararlar tarayıcıda
// taklit edilir (page.route), haritadaki binalar gerçektir. Kaydın kendisi backend/tests/servisler/test_eslesme_servisi.py'de.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'

test('onay ekranı: Enter, Hayır → haritada tıkla, ilerleme; korunan firat\'ta yok', async ({ page, request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): atlandı')
  const kampusler = await (await request.get(`${API}/kampusler`)).json()
  test.skip(!kampusler.some((k) => k.kod === 'firat-osm'), 'firat-osm içe aktarılmamış: atlandı')
  const bina = (await (await request.get(`${API}/kampusler/firat-osm/binalar`)).json())
    .find((b) => b.ad_kaynagi !== 'varsayılan')
  const surum = async () => (await (await request.get(`${API}/kampusler`)).json()).find((k) => k.kod === 'firat-osm').surum
  const once = await surum()

  const agBinasi = (kod, ad) => ({ kod, ad, tur: 'Fakülte', kat: 3, kullanici: 1, kritik: false, veri_merkezi: false,
    enlem: bina.enlem, boylam: bina.boylam, durum: 'bekliyor', geri_alinabilir: false,
    aday: { kod: bina.kod, ad: 'Adsız yapı', neden: 'konum', mesafe_m: 3, alan_m2: 900 } })
  const liste = [agBinasi('XAA', 'Birinci Kurgu Fakültesi'), agBinasi('XBB', 'İkinci Kurgu Fakültesi')]
  const kararlar = []
  await page.route('**/api/kampusler/firat-osm/**', async (yol) => {
    const istek = yol.request()
    const eslesme = istek.url().endsWith('/eslesme')
    if (istek.method() === 'GET') {
      if (!eslesme) return yol.continue()
      const n = liste.filter((b) => b.durum !== 'bekliyor').length
      return yol.fulfill({ json: { uygun: true, toplam: 2, karar_verilen: n, binalar: liste } })
    }
    if (!eslesme) return yol.abort()                              // başka hiçbir yazma sunucuya ulaşmasın
    const k = istek.postDataJSON()
    kararlar.push(k)
    liste.find((b) => b.kod === k.kod).durum = k.karar === 'evet' ? 'eslesti' : k.karar
    return yol.fulfill({ json: { kayit: null, hatalar: [], uyarilar: [], ozet: null } })
  })

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat-osm/harita')
  await page.getByRole('button', { name: 'Bina adlarını onayla (0 / 2)' }).click()
  const kart = page.getByRole('region', { name: 'Bina adı onayı' })
  await expect(kart.getByRole('heading')).toHaveText('XAA – Birinci Kurgu Fakültesi = bu bina mı?')
  // Aday vurgulu, haritanın içinde ve kartın üstünde (kart onu örtmez)
  const adayKutu = await page.locator('.eslesme-adayi').boundingBox()
  const kartKutu = await kart.boundingBox()
  expect(adayKutu.y + adayKutu.height).toBeLessThan(kartKutu.y)
  await page.keyboard.press('Enter')
  await expect(page.getByTestId('eslesme-ilerleme')).toHaveText('1 / 2')

  await expect(kart.getByRole('heading')).toContainText('XBB')
  await page.keyboard.press('Backspace')
  await expect(kart).toContainText('Haritada doğru binaya tıkla')
  await expect(page.locator('.eslesme-adayi')).toHaveCount(0)
  await page.keyboard.press('Enter')                              // aday yokken Enter bir şey onaylamaz
  await page.locator(`.bina-${bina.kod}`).click()
  await expect(page.getByTestId('eslesme-ilerleme')).toHaveText('2 / 2')
  expect(kararlar).toEqual([{ kod: 'XAA', karar: 'evet', bina: bina.kod }, { kod: 'XBB', karar: 'evet', bina: bina.kod }])
  expect(await surum()).toBe(once)

  await page.goto('/firat/harita')
  await expect(page.locator('.bina-isaret').first()).toBeAttached()
  await expect(page.getByRole('button', { name: /Bina adlarını onayla/ })).toHaveCount(0)
})

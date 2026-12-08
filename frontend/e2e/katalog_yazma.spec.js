// Katalog "Yeni model" (P7b), YALNIZ firat-deneme kampüsünde (K10). SQL sunucusu (8002), "yazma" projesi.
//   1. /firat-deneme/katalog → "+ Yeni model" → form. Fiyat -1 → backend 422 → hata fiyat alanının altında, ipucuyla
//      (doğrulama backend'de; ekran hesap yapmaz).
//   2. Fiyat düzeltilir → eklenir → kart "bu kampüse özel", kullanım 0 olarak listede görünür; formun eski 422
//      bildirimi kapanır (durum/yazma.js: form adı).
//   3. Aynı ad, farklı büyük/küçük harfle → 409 → "katalogda bu adda bir model zaten var" model adı alanının altında.
//   4. firat-deneme'nin topolojisi ve sürümü, asıl firat'ın sürümü değişmez; firat'ın kataloğuna bir şey eklenmez.
// İkinci test: korunan /firat/katalog'da "+ Yeni model" kapalı; API'den ekleme 403.
// DİKKAT: katalogda silme yok (ADR-033). Her çalıştırma firat-deneme'ye benzersiz adlı bir model bırakır (ad: "E2E deneme
// modeli <zaman>"). Ayrı test veritabanı (CLAUDE.md "Bekleyen", H5) gelince bu birikim ortadan kalkar.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const KAMPUS = 'firat-deneme'
const AD = `E2E deneme modeli ${Date.now()}`
let baslangic = null

const kampusler = async (request) => (await request.get(`${API}/kampusler`)).json()
const surum = async (request, kod) => (await kampusler(request)).find((k) => k.kod === kod)?.surum
const katalog = async (request, kod) => (await request.get(`${API}/kampusler/${kod}/katalog/cihazlar`)).json()
const ozet = async (request, kod) => (await request.get(`${API}/kampusler/${kod}/ozet`)).json()

test.beforeAll(async ({ request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): katalog yazma testi atlandı')
  test.skip((await surum(request, KAMPUS)) == null, 'firat-deneme kampüsü yok: katalog yazma testi atlandı')
  baslangic = { surum: await surum(request, KAMPUS), ozet: await ozet(request, KAMPUS),
    firatSurum: await surum(request, 'firat'), firatKatalog: (await katalog(request, 'firat')).length }
})

test('firat-deneme: yeni model → 422 alanın altında → eklenir → aynı ad 409', async ({ page, request }) => {
  await page.goto(`/${KAMPUS}/katalog`)
  const dugme = page.getByRole('button', { name: '+ Yeni model' })
  await expect(dugme).toBeEnabled()
  await dugme.click()
  const form = page.getByRole('dialog', { name: 'Yeni model' })
  await form.getByLabel('Model adı').fill(AD)
  await form.getByLabel('Tür').selectOption('ACCESS')
  await form.getByLabel('Erişim portu sayısı').fill('24')
  await form.getByLabel('Port hızı (Gbps)').fill('1')
  await form.getByLabel('Uplink sayısı').fill('2')
  await form.getByLabel('Uplink hızı (Gbps)').fill('10')
  await form.getByLabel('Birim fiyat (TL)').fill('-1')
  await form.getByRole('button', { name: 'Ekle' }).click()

  // 1. 422: hata fiyat alanının altında (öğe adı önekisiz) ve ipucu
  await expect(form.getByTestId('hata-birim_fiyat')).toHaveText('birim fiyat 0 ya da pozitif olmalı (TL)')
  await expect(form.getByLabel('Birim fiyat (TL)')).toHaveAttribute('aria-invalid', 'true')
  await expect(form).toContainText('Nasıl düzeltirim?')
  expect((await katalog(request, KAMPUS)).some((m) => m.model === AD)).toBe(false)

  // 2. düzelt → eklenir; kart listede, kampüse özel, kullanım 0
  await form.getByLabel('Birim fiyat (TL)').fill('30000')
  await form.getByRole('button', { name: 'Ekle' }).click()
  await expect(form).toBeHidden()
  const kart = page.getByRole('listitem', { name: AD })
  await expect(kart).toBeVisible()
  await expect(kart).toContainText('bu kampüse özel')
  await expect(kart).toContainText('24 × 1G + 2 × 10G uplink')
  await expect(kart).toContainText('30.000 TL')
  await expect(kart).toContainText('tasarım varsayımı (Kasım 2026)')
  await expect(kart.getByTestId('kullanim')).toHaveText('0')
  // başarıda bu formun eski 422 bildirimi kapanır (durum/yazma.js), başarı bildirimi görünür
  await expect(page.getByTestId('bildirim').filter({ hasText: 'Geçersiz istek' })).toHaveCount(0)
  await expect(page.getByTestId('bildirim').filter({ hasText: 'Model eklendi' })).toBeVisible()
  await page.screenshot({ path: 'test-sonuclari/katalog-yeni-model.png', fullPage: true })

  // 3. aynı ad (büyük harfle) → 409, hata model adı alanının altında; ikinci kayıt oluşmaz
  await dugme.click()
  await form.getByLabel('Model adı').fill(AD.toLocaleUpperCase('tr'))
  await form.getByLabel('Erişim portu sayısı').fill('24')
  await form.getByLabel('Port hızı (Gbps)').fill('1')
  await form.getByLabel('Birim fiyat (TL)').fill('1')
  await form.getByRole('button', { name: 'Ekle' }).click()
  await expect(form.getByTestId('hata-model')).toContainText('katalogda bu adda bir model zaten var')
  await expect(form.getByLabel('Model adı')).toHaveAttribute('aria-invalid', 'true')
  await page.keyboard.press('Escape')
  await expect(form).toBeHidden()
  expect((await katalog(request, KAMPUS)).filter((m) => m.model.toLocaleUpperCase('tr') === AD.toLocaleUpperCase('tr'))).toHaveLength(1)

  // 4. topoloji ve sürümler değişmez; asıl firat'ın kataloğu aynı
  expect(await surum(request, KAMPUS)).toBe(baslangic.surum)
  expect(await ozet(request, KAMPUS)).toEqual(baslangic.ozet)
  expect(await surum(request, 'firat')).toBe(baslangic.firatSurum)
  expect((await katalog(request, 'firat')).length).toBe(baslangic.firatKatalog)
})

test('korunan firat: "+ Yeni model" kapalı, API 403, katalog ve sürüm aynı', async ({ page, request }) => {
  await page.goto('/firat/katalog')
  await expect(page.getByTestId('model-karti').first()).toBeVisible()
  await expect(page.getByRole('button', { name: '+ Yeni model' })).toBeDisabled()
  const r = await request.post(`${API}/kampusler/firat/katalog/cihazlar`, { data: {
    model: AD, tur: 'ACCESS', port_sayisi: 24, port_hizi_gbps: 1, birim_fiyat: 1 } })
  expect(r.status()).toBe(403)
  expect((await katalog(request, 'firat')).length).toBe(baslangic.firatKatalog)
  expect(await surum(request, 'firat')).toBe(1)
})

// Harita'da bina ekle → taşı → sil (P5), YALNIZ firat-deneme kampüsünde (K10). SQL sunucusu (8002), "yazma" projesi.
//   0. simülasyon açıkken "+ Bina ekle" yok (simülasyonda yazma kapalı), çıkınca geri gelir.
//   1. "+ Bina ekle" → haritaya tıkla → form. Kullanıcı sayısı boş → backend 422 → "Zorunlu alan" alanın altında
//      (doğrulama backend'de). Doldurulunca PWT eklenir, seçilir; şekli olmadığı için kesikli halka işareti görünür.
//   2. Seçili binada "Taşı" → işaret sürüklenir; Kaydet'ten ÖNCE API'deki konum aynıdır (gerçek veri değişmez) →
//      Kaydet → konum değişir.
//   2b. 3B sekmesinde şekilsiz bina kutu olarak çizilir (görüntü test-sonuclari/3b-sekilsiz-kutu.png, elle kontrol).
//   2b'. 3B panelinde yazma düğmesi yok (düzenleme yalnız 2B'de); "Harita'da düzenle" aynı seçimle Harita'yı açar.
//   2c. Harita'da "Düzenle": kod salt okunur; kullanıcı sayısı boşaltılınca 422 "Boş bırakılamaz"; ad ve kat
//       değiştirilince PATCH gövdesinde YALNIZ {ad, kat} gider.
//   3. Boş binada "Sil" → kısa onay ("PWT binası silinecek. Bu işlem geri alınamaz.", odak Vazgeç'te) → Vazgeç → bina durur.
//      Binaya API'den bir cihaz eklenir (içi dolu) → "Sil" → 409 → liste onayı ("1 cihaz") → Hepsini sil.
//   3b. API'den eklenen ikinci boş bina (PWU) kısa onayla "Sil" → silinir.
//   4. firat-deneme başlangıç sayılarına döner; asıl firat'ın sürümü değişmez.
// İkinci test: korunan /firat/harita'da "+ Bina ekle", "Düzenle", "Taşı", "Sil" yok; OSM zemini açılıp kapanır, atıf görünür ve
// tercih yenilemeden sonra hatırlanır (karolar ağdan istenmez: test isteği keser). Sonunda firat sürümü değişmemiş.
// Test yarıda kalırsa afterAll yalnız bu testin eklediği binayı (cihazıyla) siler.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const KAMPUS = 'firat-deneme'
const KOD = 'PWT'
const KOD2 = 'PWU'
let eklendi = false
let baslangic = null

async function sayilar(request, kampus) {
  const [b, c] = await Promise.all([
    request.get(`${API}/kampusler/${kampus}/binalar`).then((r) => r.json()),
    request.get(`${API}/kampusler/${kampus}/cihazlar`).then((r) => r.json()),
  ])
  return { bina: b.length, cihaz: c.length }
}
const surum = async (request, kod) => (await (await request.get(`${API}/kampusler`)).json()).find((k) => k.kod === kod)?.surum
const binaKaydi = async (request, kod) => (await request.get(`${API}/kampusler/${KAMPUS}/binalar/${kod}`)).json()

test.beforeAll(async ({ request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): harita yazma testi atlandı')
  test.skip((await surum(request, KAMPUS)) == null, 'firat-deneme kampüsü yok: harita yazma testi atlandı')
  // önceki yarım kalmış çalışmadan kalan PWT varsa temizle (yalnız bu testin kodu)
  await request.delete(`${API}/kampusler/${KAMPUS}/binalar/${KOD}?zincir=true`)
  await request.delete(`${API}/kampusler/${KAMPUS}/binalar/${KOD2}?zincir=true`)
  baslangic = { deneme: await sayilar(request, KAMPUS), firatSurum: await surum(request, 'firat') }
})

test.afterAll(async ({ request }) => {
  if (eklendi) await request.delete(`${API}/kampusler/${KAMPUS}/binalar/${KOD}?zincir=true`)
  await request.delete(`${API}/kampusler/${KAMPUS}/binalar/${KOD2}?zincir=true`)      // 3b yarıda kaldıysa
})

test('haritada bina ekle → taşı → düzenle → onaylı sil (firat-deneme)', async ({ page, request }) => {
  await page.route('https://tile.openstreetmap.org/**', (r) => r.abort())
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/${KAMPUS}/harita`)
  const harita = page.locator('.leaflet-container')
  await expect(page.locator('.bina-isaret').first()).toBeVisible()

  // 0. simülasyonda yazma kapalı: hazır senaryo → "+ Bina ekle" kaybolur → çıkınca geri gelir
  const panel = page.getByRole('complementary', { name: 'Arıza senaryosu ve bina bilgisi' })
  await expect(page.getByRole('button', { name: '+ Bina ekle' })).toBeVisible()
  await panel.locator('section').nth(1).getByRole('button').first().click()
  await expect(page.getByTestId('simulasyon-seridi')).toContainText('SİMÜLASYON')
  await expect(page.getByRole('button', { name: '+ Bina ekle' })).toHaveCount(0)
  await page.getByTestId('simulasyon-seridi').getByRole('button', { name: 'Simülasyondan çık' }).click()
  await expect(page.getByRole('button', { name: '+ Bina ekle' })).toBeVisible()

  // 1. ekle: mod → tıkla → form
  await page.getByRole('button', { name: '+ Bina ekle' }).click()
  await expect(page.getByRole('status').filter({ hasText: 'Yeni binanın yerine' })).toBeVisible()
  const hk = await harita.boundingBox()
  await page.mouse.click(hk.x + hk.width * 0.3, hk.y + hk.height * 0.8)
  const form = page.getByRole('dialog', { name: 'Bina ekle' })
  await expect(form).toBeVisible()
  await form.getByLabel('Kod').fill(KOD)
  await form.getByLabel('Ad').fill('Playwright deneme binası')
  await form.getByLabel('Tür').selectOption('Diğer')
  await form.getByLabel('Kat').fill('2')
  await form.getByRole('button', { name: 'Kaydet' }).click()
  // kullanıcı sayısı boş: backend 422, alanın altında Türkçe
  await expect(form.getByLabel('Kullanıcı sayısı')).toHaveAttribute('aria-invalid', 'true')
  await expect(form.getByText('Zorunlu alan')).toBeVisible()
  await form.getByLabel('Kullanıcı sayısı').fill('120')
  await form.getByRole('button', { name: 'Kaydet' }).click()
  await expect(page.getByText(`${KOD} eklendi`)).toBeVisible()
  eklendi = true
  await expect(form).toHaveCount(0)
  await expect(page).toHaveURL(new RegExp(`secili=${KOD}`))
  await expect(page.locator(`.bina-${KOD}`)).toBeVisible()
  await expect(page.locator(`.sekilsiz-${KOD}`)).toBeVisible()                  // şekilsiz: kesikli halka
  await expect(page.locator('.lejant')).toContainText('Şekilsiz bina')

  // 2. taşı: sürükle; Kaydet'ten önce veri aynı
  const once = await binaKaydi(request, KOD)
  await panel.getByRole('button', { name: 'Taşı' }).click()
  const isaret = page.locator('.tasima-isaret')
  await expect(isaret).toBeVisible()
  const ik = await isaret.boundingBox()
  await page.mouse.move(ik.x + ik.width / 2, ik.y + ik.height / 2)
  await page.mouse.down()
  await page.mouse.move(ik.x + ik.width / 2 + 90, ik.y + ik.height / 2 - 60, { steps: 8 })
  // Son hareketten sonra, fare BIRAKILMADAN ekran yeniden çizilsin: "eklendi" bildiriminin süresi dolar (7 sn). Eskiden her
  // çizimde işarete yeni konum dizisi verildiği için işaret eski yerine geri sıçrıyor, dragend eski konumu bildiriyor ve
  // taşıma sessizce kayboluyordu (Harita2B: TasimaIsareti, useMemo). Bu adım o hatayı her seferinde üretir.
  await expect(page.getByText(`${KOD} eklendi`)).toHaveCount(0, { timeout: 9000 })
  await page.mouse.up()
  await expect(page.getByTestId('tasima-konumu')).toBeVisible()                 // şerit yeni konumu gösteriyor
  expect(await binaKaydi(request, KOD)).toEqual(once)                            // henüz kaydedilmedi
  await page.getByRole('status').filter({ hasText: 'taşınıyor' }).getByRole('button', { name: 'Kaydet' }).click()
  await expect(page.getByText(`${KOD} taşındı`)).toBeVisible()
  await expect(isaret).toHaveCount(0)
  const sonra = await binaKaydi(request, KOD)
  expect(sonra.boylam).toBeGreaterThan(once.boylam)                              // doğuya
  expect(sonra.enlem).toBeGreaterThan(once.enlem)                                // kuzeye

  // 2b. 3B: şekilsiz bina basit kutu olarak çizilir; sahne hatasız açılır, panel binayı gösterir (görüntü: elle kontrol)
  await page.goto(`/${KAMPUS}/3b?secili=${KOD}`)
  await expect(page.locator('canvas')).toBeVisible()
  await expect(panel.getByRole('heading', { name: 'Playwright deneme binası' })).toBeVisible()
  // Proje kuralı (8 Aralık): düzenleme yalnız 2B'de, 3B görüntüleme. 3B panelinde yazma düğmesi yok, bağlantı var
  for (const ad of ['Düzenle', 'Taşı', 'Sil']) await expect(panel.getByRole('button', { name: ad })).toHaveCount(0)
  const haritadaDuzenle = panel.getByRole('link', { name: "Harita'da düzenle" })
  await expect(haritadaDuzenle).toBeVisible()
  await page.screenshot({ path: 'test-sonuclari/3b-sekilsiz-kutu-panel.png' })
  await page.getByRole('button', { name: 'Tüm kampüs' }).click()                  // kutu hangi bölgede olursa görünsün
  await page.waitForTimeout(2500)                                                  // kamera geçişi ve ilk kareler
  await page.screenshot({ path: 'test-sonuclari/3b-sekilsiz-kutu.png' })
  // ("Tüm kampüs" seçimi kaldırır; bağlantıya adresle dönülür: aynı seçimle Harita)
  await page.goto(`/${KAMPUS}/3b?secili=${KOD}`)
  await haritadaDuzenle.click()
  await expect(page).toHaveURL(new RegExp(`/${KAMPUS}/harita\\?secili=${KOD}$`))
  await expect(page.locator(`.sekilsiz-${KOD}`)).toBeVisible()

  // 2c. düzenle (Harita): yalnız değişen alanlar PATCH'e
  // Bütün PATCH gövdeleri toplanır (waitForRequest, olay geç gelirse önceki 422 isteğini yakalayabiliyordu)
  const patchlar = []
  page.on('request', (r) => { if (r.method() === 'PATCH' && r.url().endsWith(`/binalar/${KOD}`)) patchlar.push(r.postDataJSON()) })
  await panel.getByRole('button', { name: 'Düzenle' }).click()
  const duzen = page.getByRole('dialog', { name: 'Binayı düzenle' })
  await expect(duzen.getByLabel('Kod')).toHaveValue(KOD)
  await expect(duzen.getByLabel('Kod')).toHaveAttribute('readonly', '')
  await expect(duzen.getByLabel('Kullanıcı sayısı')).toHaveValue('120')
  await duzen.getByLabel('Kullanıcı sayısı').fill('')
  await duzen.getByRole('button', { name: 'Kaydet' }).click()
  await expect(duzen.getByText('Boş bırakılamaz')).toBeVisible()                 // backend 422, Türkçe
  await duzen.getByLabel('Kullanıcı sayısı').fill('120')
  await duzen.getByLabel('Ad').fill('Playwright deneme binası (düzenlendi)')
  await duzen.getByLabel('Kat').fill('3')
  await duzen.getByRole('button', { name: 'Kaydet' }).click()
  await expect(page.getByText(`${KOD} güncellendi`)).toBeVisible()
  // iki istek: 422 alan boşaltılmış kullanıcı sayısı, sonra yalnız değişen iki alan (kod ve değişmeyenler yok)
  await expect.poll(() => patchlar).toEqual([{ kullanici: '' }, { ad: 'Playwright deneme binası (düzenlendi)', kat: 3 }])
  await expect(duzen).toHaveCount(0)
  expect(await binaKaydi(request, KOD)).toMatchObject({ ad: 'Playwright deneme binası (düzenlendi)', kat: 3, kullanici: 120,
    enlem: sonra.enlem, boylam: sonra.boylam })

  // 3. boş bina: kısa onay; Vazgeç → bina durur
  await page.screenshot({ path: 'test-sonuclari/harita-sekilsiz-isaret.png' })
  await panel.getByRole('button', { name: 'Sil' }).click()
  const onay = page.getByRole('alertdialog')
  await expect(onay).toContainText(`${KOD} binası silinecek. Bu işlem geri alınamaz.`)
  await expect(onay.getByRole('button', { name: 'Vazgeç' })).toBeFocused()
  await onay.getByRole('button', { name: 'Vazgeç' }).click()
  await expect(onay).toHaveCount(0)
  expect((await request.get(`${API}/kampusler/${KAMPUS}/binalar/${KOD}`)).status()).toBe(200)

  // içi dolu bina: kısa onay sorulmaz; backend 409 → silinecekler listesiyle onay
  const c = await request.post(`${API}/kampusler/${KAMPUS}/cihazlar`, { data: { bina: KOD, tur: 'ACCESS', kat: 1 } })
  expect(c.status()).toBe(201)
  await page.reload()
  await panel.getByRole('button', { name: 'Sil' }).click()
  await expect(onay).toContainText('1 cihaz')
  await onay.getByRole('button', { name: 'Hepsini sil' }).click()
  await expect(page.getByText(`${KOD} silindi`)).toBeVisible()
  await expect(page.locator(`.bina-${KOD}`)).toHaveCount(0)
  eklendi = false

  // 3b. boş bina kısa onayla silinir
  const b2 = await request.post(`${API}/kampusler/${KAMPUS}/binalar`, { data: { kod: KOD2, ad: 'Playwright boş bina',
    tur: 'Diğer', kat: 1, kullanici: 10, enlem: sonra.enlem, boylam: sonra.boylam } })
  expect(b2.status()).toBe(201)
  await page.goto(`/${KAMPUS}/harita?secili=${KOD2}`)
  await panel.getByRole('button', { name: 'Sil' }).click()
  await expect(onay).toContainText(`${KOD2} binası silinecek. Bu işlem geri alınamaz.`)
  await onay.getByRole('button', { name: 'Sil', exact: true }).click()
  await expect(page.getByText(`${KOD2} silindi`)).toBeVisible()
  await expect(page.locator(`.bina-${KOD2}`)).toHaveCount(0)

  // 4. başlangıca döndü; asıl firat'a yazılmadı
  expect(await sayilar(request, KAMPUS)).toEqual(baslangic.deneme)
  expect(await surum(request, 'firat')).toBe(baslangic.firatSurum)
})

test('korunan firat haritası: düzenleme düğmeleri yok; OSM zemini isteğe bağlı ve hatırlanır', async ({ page, request }) => {
  let karoIstegi = 0
  await page.route('https://tile.openstreetmap.org/**', (r) => { karoIstegi += 1; return r.abort() })
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/harita?secili=MUH')
  const panel = page.getByRole('complementary', { name: 'Arıza senaryosu ve bina bilgisi' })
  await expect(panel.getByRole('heading', { level: 2 }).last()).toBeVisible()
  await expect(page.getByTestId('serit-korunan')).toBeVisible()
  await expect(page.getByRole('button', { name: '+ Bina ekle' })).toHaveCount(0)
  await expect(panel.getByRole('button', { name: 'Taşı' })).toHaveCount(0)
  await expect(panel.getByRole('button', { name: 'Sil' })).toHaveCount(0)
  await expect(panel.getByRole('button', { name: 'Düzenle' })).toHaveCount(0)
  await expect(page.locator('.sekilsiz-isaret')).toHaveCount(0)                 // Fırat'ın 20 binasının şekli var

  // zemin: varsayılan karosuz (karo istenmez, koyu karo katmanı yok). Fırat'ın 3 binasının şekli (KUT, TEK, EGT)
  // OpenStreetMap'ten: ODbL atfı zemin kapalıyken de görünür (ADR-034). Atfı olmayan kampüs aşağıdaki testte.
  const osm = page.getByRole('button', { name: /OSM zemini/ })
  await expect(osm).toHaveAttribute('aria-pressed', 'false')
  await expect(page.locator('.osm-koyu')).toHaveCount(0)
  await expect(page.locator('.leaflet-control-attribution')).toContainText('OpenStreetMap')
  expect(karoIstegi).toBe(0)
  await osm.click()
  await expect(osm).toHaveAttribute('aria-pressed', 'true')
  await expect(page.locator('.leaflet-control-attribution')).toContainText('OpenStreetMap katkıcıları')
  await expect(page.locator('.osm-koyu')).toHaveCount(1)
  await expect.poll(() => karoIstegi).toBeGreaterThan(0)
  await page.reload()                                                           // tercih tarayıcıda hatırlanır
  await expect(page.getByRole('button', { name: /OSM zemini/ })).toHaveAttribute('aria-pressed', 'true')
  await page.getByRole('button', { name: /OSM zemini/ }).click()                // kapat (sonraki çalışmalar temiz başlasın)
  await expect(page.locator('.osm-koyu')).toHaveCount(0)
  await expect(page.locator('.leaflet-control-attribution')).toContainText('OpenStreetMap')   // OSM şekilleri yüzünden

  expect(await surum(request, 'firat')).toBe(1)
})

test('OSM şekli ve sınırı olmayan kampüs (deneme): zemin kapalıyken OSM atfı yok', async ({ page, request }) => {
  // deneme: H2 denemelerinden kalan 3 bina, hepsi API'den eklenmiş, şekilsiz; sınır yok. Hiçbir şey yazılmaz.
  let karoIstegi = 0
  await page.route('https://tile.openstreetmap.org/**', (r) => { karoIstegi += 1; return r.abort() })
  const surumOnce = await surum(request, 'deneme')
  await page.goto('/deneme/harita')
  await expect(page.locator('.sekilsiz-isaret').first()).toBeVisible()          // harita çizildi (şekilsiz binalar)
  await expect(page.locator('path.bina-sekli')).toHaveCount(0)
  await expect(page.getByRole('button', { name: /OSM zemini/ })).toHaveAttribute('aria-pressed', 'false')
  await expect(page.locator('.osm-koyu')).toHaveCount(0)
  await expect(page.locator('.leaflet-control-attribution')).toBeVisible()
  await expect(page.locator('.leaflet-control-attribution')).not.toContainText('OpenStreetMap')
  expect(karoIstegi).toBe(0)
  expect(await surum(request, 'deneme')).toBe(surumOnce)
})

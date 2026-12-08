// Mantıksal ekranda yazma (P3b), YALNIZ firat-deneme kampüsünde (K10). Akış:
//   1. paletten erişim switch'i MUH binasına sürüklenir → form backend önerisiyle dolu → Kaydet → MUH-AS?? eklenir
//   2. yeni switch'ten kablo çekilirken adaylar ucunun eledikleri soluk, MUH-AS10 adaydır (aynı binada halka kablosu);
//      MUH-AS10'a bırakılır → halka kablosu eklenir
//   2b. portu dolu AP'den (MUH-AP001, 1/1) kablo çekilmek istenir: ucuna gelince ve sürüklerken neden yazılır
//       ("Boş port yok (1/1 dolu)", adaylar ucunun kaynak_dolu + kaynak_port bilgisinden), kablo eklenmez
//   3. yeni switch silinir → 409 + onay penceresi ("1 bağlantı") → Hepsini sil → cihaz ve kablosu gider
//   4. firat-deneme başlangıç sayılarına döner; asıl firat'ın sürümü değişmemiştir
// İkinci test (P3c, ADR-031): korunan /firat/mantiksal salt okunur: şerit + firat-deneme bağlantısı, palet ve kablo
// uçları kapalı, Düzenle/Sil yok; API'den yazma 403 ve firat'ın sürümü değişmez.
// Test yarıda kalırsa afterAll yalnız bu testin eklediği cihazı (kablolarıyla) siler.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const KAMPUS = 'firat-deneme'
let eklenen = null
let baslangic = null

async function sayilar(request, kampus) {
  const [c, b] = await Promise.all([
    request.get(`${API}/kampusler/${kampus}/cihazlar`).then((r) => r.json()),
    request.get(`${API}/kampusler/${kampus}/baglantilar?hepsi=true`).then((r) => r.json()),
  ])
  return { cihaz: c.length, baglanti: b.length }
}
const surum = async (request, kod) => (await (await request.get(`${API}/kampusler`)).json()).find((k) => k.kod === kod)?.surum

test.beforeAll(async ({ request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): yazma testi atlandı')
  test.skip((await surum(request, KAMPUS)) == null, 'firat-deneme kampüsü yok: yazma testi atlandı')
  baslangic = { deneme: await sayilar(request, KAMPUS), firatSurum: await surum(request, 'firat') }
})

test.afterAll(async ({ request }) => {
  if (eklenen) await request.delete(`${API}/kampusler/${KAMPUS}/cihazlar/${eklenen}?zincir=true`)
})

test('sürükle-bırak ile cihaz, adaylarla kablo, onaylı silme (firat-deneme)', async ({ page, request }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto(`/${KAMPUS}/mantiksal`)
  await page.getByLabel('MUH binasını aç').click()
  await expect(page.locator('.react-flow__node[data-id="MUH-AS10"]')).toBeVisible()

  // 1. paletten sürükle-bırak
  // grubun alt ortası (sol üst köşe araç çubuğunun altında kalabilir). force: o noktada bir cihaz da olabilir;
  // uygulama binayı bırakılan noktanın koordinatından bulur (alan/yazma.js: birakilanBina), alttaki öğeden değil
  const grup = page.locator('.react-flow__node[data-id="grup:MUH"]')
  const gk = await grup.boundingBox()
  await page.getByRole('button', { name: 'Erişim switch 48×1G + 4×10G' }).dragTo(grup,
    { targetPosition: { x: gk.width / 2, y: gk.height - 12 }, force: true })
  const form = page.getByRole('dialog', { name: 'Cihaz ekle' })
  await expect(form).toBeVisible()
  eklenen = await form.getByLabel('Kod').inputValue()
  expect(eklenen).toMatch(/^MUH-AS\d+$/)
  await form.getByRole('button', { name: 'Kaydet' }).click()
  await expect(page.getByText(`${eklenen} eklendi`)).toBeVisible()
  await expect(page).toHaveURL(new RegExp(`secili=${eklenen}`))
  const yeni = page.locator(`.react-flow__node[data-id="${eklenen}"]`)
  await expect(yeni).toBeVisible()

  // 2. kablo: yeni switch'in alt ucundan sürükle; adaylar gelince soluk/aday sınıfları
  await yeni.hover()
  const uc = await yeni.locator('.react-flow__handle[data-handleid="alt-c"]').boundingBox()
  await page.mouse.move(uc.x + uc.width / 2, uc.y + uc.height / 2)
  await page.mouse.down()
  await page.mouse.move(uc.x + 40, uc.y + 60, { steps: 5 })
  // adaylar ucunun cevabı ekrana yansıdı: bağlanamayanlar soluk (ekran dışındakiler çizilmez, sayıya bakılır)
  await expect.poll(() => page.locator('.react-flow__node.soluk').count()).toBeGreaterThan(0)
  await expect(page.locator('.react-flow__node[data-id="MUH-AS10"]')).toHaveClass(/aday/)
  const hedef = await page.locator('.react-flow__node[data-id="MUH-AS10"]').boundingBox()
  await page.mouse.move(hedef.x + hedef.width / 2, hedef.y + hedef.height / 2, { steps: 10 })
  await page.mouse.up()
  await expect(page.getByText(new RegExp(`Kablo eklendi: ${eklenen} ↔ MUH-AS10`))).toBeVisible()
  await expect(page.locator('.react-flow__node.soluk')).toHaveCount(0)                 // sürükleme bitti

  // 2b. dolu AP: neden görünür (önceden hiçbir şey söylemiyordu, 8 Aralık elle deneme adım 3)
  // adresle açılır (kapalı gruptaki AP doğrudan açılır, görünüm ona kayar); yeni switch ekranı başka yere kaydırmış olabilir
  await page.goto(`/${KAMPUS}/mantiksal?secili=MUH-AP001`)
  const ap = page.locator('.react-flow__node[data-id="MUH-AP001"]')
  await expect(ap).toBeVisible()
  await ap.hover()
  const apUc = await ap.locator('.react-flow__handle[data-handleid="alt-c"]').boundingBox()
  await page.mouse.move(apUc.x + apUc.width / 2, apUc.y + apUc.height / 2)
  const neden = page.getByTestId('kablo-nedeni')
  await expect(neden).toHaveText(/MUH-AP001: Boş port yok \(1\/1 dolu\)/)          // uca gelince, sürüklemeden önce
  await page.mouse.down()
  await page.mouse.move(apUc.x + 40, apUc.y + 60, { steps: 5 })
  await expect(ap).toHaveClass(/kaynakDolu/)
  await expect(neden).toHaveText(/Boş port yok \(1\/1 dolu\)/)
  await page.mouse.up()
  await expect(page.getByRole('status').filter({ hasText: 'MUH-AP001: Boş port yok (1/1 dolu)' }).first()).toBeVisible()
  await expect(ap).not.toHaveClass(/kaynakDolu/)                                        // sürükleme bitti

  // 3. onaylı silme (yeni switch'e adresle dönülür: 2b görünümü AP'ye kaydırdı)
  await page.goto(`/${KAMPUS}/mantiksal?secili=${eklenen}`)
  await expect(yeni).toBeVisible()
  await yeni.click()
  await page.getByRole('complementary', { name: 'Seçili öğe' }).getByRole('button', { name: 'Sil' }).click()
  const onay = page.getByRole('alertdialog')
  await expect(onay).toContainText('1 bağlantı')
  await onay.getByRole('button', { name: 'Hepsini sil' }).click()
  await expect(page.getByText(`${eklenen} silindi`)).toBeVisible()
  await expect(yeni).toHaveCount(0)
  eklenen = null

  // 4. başlangıca döndü; asıl firat'a yazılmadı
  expect(await sayilar(request, KAMPUS)).toEqual(baslangic.deneme)
  expect(await surum(request, 'firat')).toBe(baslangic.firatSurum)
})

test('korunan örnek kampüs salt okunur: şerit, kapalı palet ve uçlar, API 403 (firat, ADR-031)', async ({ page, request }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/mantiksal?secili=MUH-AS01')
  const serit = page.getByTestId('serit-korunan')
  await expect(serit).toContainText('Salt okunur örnek kampüs')
  await expect(serit).toContainText('denemeler için firat-deneme')
  await expect(page.getByTestId('palet-kapali')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Erişim switch 48×1G + 4×10G' })).toHaveCount(0)
  // kablo uçları bağlanamaz (React Flow: connectable sınıfı yok) ve seçili panelde Düzenle/Sil yok
  const cihaz = page.locator('.react-flow__node[data-id="MUH-AS01"]')
  await expect(cihaz).toBeVisible()
  await expect(cihaz.locator('.react-flow__handle.connectable')).toHaveCount(0)
  const panel = page.getByRole('complementary', { name: 'Seçili öğe' })
  await expect(panel.getByRole('heading', { name: 'MUH-AS01' })).toBeVisible()
  await expect(panel.getByRole('button', { name: 'Sil' })).toHaveCount(0)
  await expect(panel.getByRole('button', { name: 'Düzenle' })).toHaveCount(0)

  // API: korunan kampüse yazma 403. Güvenli istek: MUH-AS01 ↔ MUH-DS01 kablosu (L0047) zaten var; koruma
  // olmasaydı bile 409 döner ve hiçbir şey yazılmazdı (asıl firat'a silme/ekleme denemesi yapılmaz)
  const r = await request.post(`${API}/kampusler/firat/baglantilar`, { data: { uclar: ['MUH-AS01', 'MUH-DS01'] } })
  expect(r.status()).toBe(403)
  expect((await r.json()).detail).toBe('Bu örnek kampüs salt okunur; denemeler için firat-deneme kullanın.')
  expect(await surum(request, 'firat')).toBe(baslangic.firatSurum)

  // geçiş bağlantısı aynı sekmede deneme kampüsünü açar; orada palet açık, şerit yok
  await serit.getByRole('link', { name: 'firat-deneme' }).click()
  await expect(page).toHaveURL(/\/firat-deneme\/mantiksal/)
  await expect(page.getByTestId('serit-korunan')).toHaveCount(0)
  await expect(page.getByRole('button', { name: 'Erişim switch 48×1G + 4×10G' })).toBeVisible()
})

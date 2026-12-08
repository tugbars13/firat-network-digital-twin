// Arıza simülasyonu (P4), asıl firat'ta (korunan kampüs, SQL sunucusu 8002). Simülasyon yazma DEĞİLDİR:
// POST /senaryo yalnız hesaplar; korunan kampüste 403 almaz ve firat'ın sürümü değişmez. Test hiçbir şey yazmaz.
//   1. /firat/mantiksal'da MUH-DS01 (Batı dağıtım) seçilir → "Arıza simüle et"
//   2. şerit: SİMÜLASYON · gerçek veri değişmedi + özet; Batı'nın yedeksiz binaları kırmızı, MUH yedekte; palet kapalı
//   3. Harita sekmesi: simülasyon sürer; aynı binalar kırmızı, MUH yedekte
//   4. "Simülasyondan çık" → şerit gider, binalar normale döner; firat sürümü aynı
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8002/api'
const surum = async (request, kod) => (await (await request.get(`${API}/kampusler`)).json()).find((k) => k.kod === kod)?.surum

test('arıza simülasyonu: Mantıksal → Harita aynı sonuç → çık (firat, salt okunur)', async ({ page, request }) => {
  const s = await (await request.get(`${API}/saglik`)).json()
  test.skip(s.veritabani !== 'erişilebilir', 'Veritabanı kapalı (Docker): simülasyon testi atlandı')
  const ilkSurum = await surum(request, 'firat')
  // Beklenen sonuç ekranda hesaplanmaz; aynı uçtan alınır (testin kendisi de kural kopyalamasın)
  const beklenen = await (await request.post(`${API}/kampusler/firat/senaryo`,
    { data: { arizali_cihazlar: ['MUH-DS01'] } })).json()
  expect(beklenen.cevrimdisi_binalar.length).toBeGreaterThan(0)
  expect(beklenen.yedege_gecen_binalar).toContain('MUH')

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/mantiksal?secili=MUH-DS01')
  const panel = page.getByRole('complementary', { name: 'Seçili öğe' })
  await expect(panel.getByRole('heading', { name: 'MUH-DS01' })).toBeVisible()
  await panel.getByRole('button', { name: 'Arıza simüle et' }).click()

  // 2. şerit + Mantıksal renkleri
  const serit = page.getByTestId('simulasyon-seridi')
  await expect(serit).toContainText('SİMÜLASYON')
  await expect(serit).toContainText('gerçek veri değişmedi')
  await expect(page.getByTestId('simulasyon-ozeti')).toHaveText(new RegExp(`${beklenen.cevrimdisi_binalar.length} bina koptu`))
  await expect(page.getByTestId('simulasyon-ozeti')).toContainText(`${beklenen.yedege_gecen_binalar.length} bina yedeğe geçti`)
  await expect(page.locator('.react-flow__node[data-id="MUH-DS01"]')).toHaveClass(/sim-arizali/)
  await expect(panel.getByRole('button', { name: 'Arızayı kaldır' })).toBeVisible()
  // bütün kampüs ekrana sığsın (ekran dışındaki düğümler çizilmez, ADR-027 K7)
  await page.getByRole('button', { name: 'Hepsini kapat' }).click()
  for (const b of beklenen.cevrimdisi_binalar) {
    await expect(page.locator(`.react-flow__node[data-id="grup:${b}"]`)).toHaveClass(/sim-kopuk/)
  }
  await expect(page.locator('.react-flow__node[data-id="grup:MUH"]')).toHaveClass(/sim-yedekte/)
  await expect(page.getByTestId('palet-kapali')).toBeVisible()                     // simülasyonda yazma kapalı
  await page.screenshot({ path: 'test-sonuclari/simulasyon-mantiksal.png' })

  // 3. Harita: simülasyon sürer, aynı binalar
  await page.getByRole('navigation', { name: 'Ekranlar' }).getByRole('link', { name: 'Harita' }).click()
  await expect(page).toHaveURL(/\/firat\/harita/)
  await expect(serit).toBeVisible()
  for (const b of beklenen.cevrimdisi_binalar) {
    await expect(page.locator(`path.bina-${b}`)).toHaveClass(/durum-cevrimdisi/)
  }
  await expect(page.locator('path.bina-MUH')).toHaveClass(/durum-yedekte/)
  await page.waitForTimeout(600)                // harita açılışındaki sığdırma animasyonu bitsin (yalnız görüntü için)
  await page.screenshot({ path: 'test-sonuclari/simulasyon-harita.png' })

  // 4. çık → normale döner
  await serit.getByRole('button', { name: 'Simülasyondan çık' }).click()
  await expect(page.getByTestId('simulasyon-seridi')).toHaveCount(0)
  for (const b of [...beklenen.cevrimdisi_binalar, 'MUH']) {
    await expect(page.locator(`path.bina-${b}`)).toHaveClass(/durum-ayakta/)
  }
  expect(await surum(request, 'firat')).toBe(ilkSurum)                          // gerçek veri değişmedi
})

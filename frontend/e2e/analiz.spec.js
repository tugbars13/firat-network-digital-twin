// Analiz panosu (P8b), firat (CSV, okuma projesi; hiçbir şey yazmaz):
//   1. 4 sonuç kartı üst çubuktaki sayaçlarla aynı (25 / 11 / 9 / 0).
//   2. 20:1 grafiği görünür: 19 çubuk, 9'u aşımlı (kırmızı + "⚠ … aşım"), en uzun MUH; eşik çizgisi ve etiketi;
//      "Hesaplanamayan: BIDB" notu. Sayılar API'den (analiz/kapasite) okunup karşılaştırılır.
//   3. Çubuğun üzerine gelince bina adı + oran; tıklayınca Harita'da MUH seçili açılır.
//   4. N-1 tablosu: 7 satır, etkisiz 2'si (çekirdekler) soluk + "✓ etkisiz"; ilk satır MUH-DS01 → "Simülasyonda aç" → Mantıksal'da SİMÜLASYON şeridi ve /senaryo ile aynı özet.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8001/api/kampusler/firat'

test('analiz: kartlar, 20:1 grafiği (9 aşım), Harita\'ya geçiş, N-1 → simülasyon', async ({ page, request }) => {
  const kapasite = await (await request.get(`${API}/analiz/kapasite`)).json()
  const n1 = await (await request.get(`${API}/analiz/yedeklilik`)).json()

  await page.goto('/firat/analiz')
  const kartlar = page.getByRole('list', { name: 'Sonuç kartları' })
  for (const etiket of ['SPOF: 25', 'Yedeksiz bina: 11', '20:1 aşımı: 9', 'Çevrimdışı bina: 0']) {
    await expect(kartlar.getByLabel(etiket)).toBeVisible()
  }

  const grafik = page.getByTestId('oran-grafigi')
  await expect(grafik).toBeVisible()
  const cubuklar = page.getByTestId('oran-cubugu')
  await expect(cubuklar).toHaveCount(kapasite.binalar.length)
  await expect(page.locator('[data-testid="oran-cubugu"][data-asim="true"]')).toHaveCount(9)
  expect(kapasite.asan_sayisi).toBe(9)
  await expect(cubuklar.first()).toContainText('⚠ 39,4 aşım')
  await expect(page.getByTestId('esik-cizgisi')).toContainText('20:1 · tasarım varsayımı')
  await expect(page.getByTestId('hesaplanamayan')).toHaveText(/Hesaplanamayan: BIDB \(veri merkezi; bina hattı yok\)/)
  // aşan çubuklar gerçekten kırmızı (tasarım değişkeni --durum-hata), altındakiler değil
  const renk = (i) => cubuklar.nth(i).locator('rect').nth(1).evaluate((e) => getComputedStyle(e).fill)
  expect(await renk(0)).toBe('rgb(248, 113, 113)')
  expect(await renk(9)).not.toBe('rgb(248, 113, 113)')
  await page.screenshot({ path: 'test-sonuclari/analiz.png', fullPage: true })

  await cubuklar.first().hover()
  await expect(page.getByTestId('grafik-odak')).toContainText(`${kapasite.binalar[0].ad} (MUH): 39,4:1`)
  await cubuklar.first().click()
  await expect(page).toHaveURL(/\/firat\/harita\?secili=MUH$/)

  await page.goto('/firat/analiz')
  const ilk = page.getByTestId('n1-satiri').first()
  await expect(ilk).toContainText('MUH-DS01')
  await expect(ilk).toContainText(String(n1.satirlar[0].erisilemeyen_cihaz))
  // etkisiz satırlar (backend: yalnız çekirdekler) gizlenmez; soluk ve "✓ etkisiz" metniyle
  const etkisiz = page.locator('[data-testid="n1-satiri"][data-etkisiz="true"]')
  await expect(etkisiz).toHaveCount(n1.satirlar.filter((s) => s.etkisiz).length)
  await expect(etkisiz).toHaveCount(2)
  await expect(etkisiz.first()).toContainText('✓ etkisiz')
  await expect(page.getByTestId('n1-satiri')).toHaveCount(7)
  await page.getByTestId('n1-tablosu').screenshot({ path: 'test-sonuclari/analiz-n1.png' })
  await ilk.getByRole('button', { name: 'Simülasyonda aç' }).click()
  await expect(page).toHaveURL(/\/firat\/mantiksal\?secili=MUH-DS01$/)
  await expect(page.getByTestId('simulasyon-seridi')).toContainText('SİMÜLASYON')
  await expect(page.getByTestId('simulasyon-ozeti')).toContainText(`${n1.satirlar[0].kopan_binalar.length} bina koptu`)
  await page.screenshot({ path: 'test-sonuclari/analiz-simulasyon.png' })
})

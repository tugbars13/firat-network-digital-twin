// Mantıksal topoloji ekranı (P2): açılır, 733 cihaz ve 763 bağlantının hepsi gösterilebilir, seçim paneli çalışır.
// Süreler tarayıcının içinde ölçülür (tıklama → düğüm DOM'da); hedef K7: aç/kapa < 200 ms. Sonuçlar konsola yazılır
// ve test-sonuclari/mantiksal-olcum.json'a kaydedilir (belgeye elle aktarılır: ADR-027 uygulama notu).
import { writeFileSync } from 'node:fs'
import { expect, test } from '@playwright/test'

const olcum = {}

// Tarayıcıda: işlemi başlat, seçici DOM'da görünene (ya da koşul doğru olana) kadar kare kare bekle, süreyi döndür
async function sure(page, baslat, kosul) {
  return page.evaluate(async ([b, k]) => {
    const t0 = performance.now()
    // eslint-disable-next-line no-new-func
    new Function(b)()
    const kontrol = new Function(k)
    await new Promise((res) => { const bak = () => (kontrol() ? res() : requestAnimationFrame(bak)); bak() })
    return Math.round(performance.now() - t0)
  }, [baslat, kosul])
}

test('Mantıksal: açılış, bina açma, hepsini açma (733 / 763), seçim', async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 })
  const t0 = Date.now()
  await page.goto('/firat/mantiksal')
  await expect(page.locator('.react-flow__node[data-id="grup:MUH"]')).toBeVisible()
  olcum.acilis_ms = Date.now() - t0
  await expect(page.getByTestId('mantiksal-sayim')).toHaveText(/5 \/ 733 cihaz · 7 \/ 763 bağlantı/)
  expect(await page.locator('.react-flow__node').count()).toBe(25)
  await page.screenshot({ path: 'test-sonuclari/mantiksal-kapali.png' })

  // MUH binasını aç (en kalabalık bina: 10 switch, 64 AP)
  olcum.bina_ac_ms = await sure(page,
    'document.querySelector(\'[aria-label="MUH binasını aç"]\').click()',
    'return !!document.querySelector(\'.react-flow__node[data-id="MUH-AS01"]\')')
  await page.waitForTimeout(500)
  await page.screenshot({ path: 'test-sonuclari/mantiksal-muh-acik.png' })

  // Bir AP sayacını aç
  olcum.ap_ac_ms = await sure(page,
    'document.querySelector(\'.react-flow__node[data-id="ap:MUH-AS01"] button\').click()',
    'return !!document.querySelector(\'.react-flow__node[data-id="MUH-AP001"]\')')

  // Cihaz seç → panel + adres
  await page.locator('.react-flow__node[data-id="MUH-AS01"]').click()
  await expect(page).toHaveURL(/secili=MUH-AS01/)
  const panel = page.getByRole('complementary', { name: 'Seçili öğe' })
  await expect(panel.getByRole('heading', { name: 'MUH-AS01' })).toBeVisible()
  await expect(panel.getByText(/port kullanılıyor|port dolu/)).toBeVisible()
  await page.waitForTimeout(400)
  await page.screenshot({ path: 'test-sonuclari/mantiksal-secili.png' })

  // Hepsini aç (AP dahil): 733 cihaz, 763 bağlantı
  olcum.hepsini_ac_ms = await sure(page,
    '[...document.querySelectorAll("button")].find((b) => b.textContent.startsWith("Hepsini aç")).click()',
    'return document.querySelector(\'[data-testid="mantiksal-sayim"]\').textContent.startsWith("733")')
  await expect(page.getByTestId('mantiksal-sayim')).toHaveText(/733 \/ 733 cihaz · 763 \/ 763 bağlantı/)
  await page.waitForTimeout(600)
  olcum.hepsi_acik_dom_dugum = await page.locator('.react-flow__node').count()   // yalnız ekrandakiler çizilir
  await page.screenshot({ path: 'test-sonuclari/mantiksal-hepsi-acik.png' })

  // Hepsi açıkken kaydırma: yakınlaştırıp sürükle (çizilen düğümler değişir)
  olcum.hepsini_kapat_ms = await sure(page,
    '[...document.querySelectorAll("button")].find((b) => b.textContent === "Hepsini kapat").click()',
    'return document.querySelector(\'[data-testid="mantiksal-sayim"]\').textContent.startsWith("5 ")')
  // seçili cihaz kapanan grubun içindeydi → seçim binaya geçer
  await expect(page).toHaveURL(/secili=MUH(&|$)/)

  // Adresten açılış: kapalı gruptaki bir AP doğrudan açılır ve seçilir (P6 "Göster" bağlantıları buna dayanır)
  await page.goto('/firat/mantiksal?secili=TIP-AP010')
  await expect(page.locator('.react-flow__node[data-id="TIP-AP010"]')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'TIP-AP010' })).toBeVisible()

  // Seçim görünümler arasında ortak: Harita'da cihazın binası seçili
  await page.getByRole('link', { name: 'Harita' }).click()
  await expect(page).toHaveURL(/harita\?secili=TIP-AP010/)
  await expect(page.getByRole('heading', { name: /TIP/ }).first()).toBeVisible()

  console.info('Mantıksal ölçüm:', JSON.stringify(olcum))
  writeFileSync('test-sonuclari/mantiksal-olcum.json', JSON.stringify(olcum, null, 2))
  expect(olcum.bina_ac_ms).toBeLessThan(200)
  expect(olcum.ap_ac_ms).toBeLessThan(200)
})

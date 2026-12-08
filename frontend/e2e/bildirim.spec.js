// Senaryo hatası bildirimleri (8 Aralık), okuma projesi (CSV; hiçbir şey yazmaz). Hata yapay üretilir (route → 400):
// gerçek veride temel istek bütün kampüslerde 200 döner (8 Aralık kontrolü).
// Bulgu (P6b ölçümü): tek arızaya İKİ bildirim. Kök neden: simülasyon kapalıyken de giden temel /senaryo isteğinin
// (boş arıza listesi; Harita/3B temel bina durumunu ondan boyar) hatası da "simülasyon hatası" diye bildiriliyordu.
// Şimdi: açılışta tek bildirim "Bina durumları hesaplanamadı"; arızada tek simülasyon hatası; sekme değişince tekrar yok.
import { expect, test } from '@playwright/test'

test('senaryo hatası: açılışta bina durumu uyarısı, simülasyonda tek simülasyon hatası', async ({ page }) => {
  let istek = 0
  await page.route('**/api/kampusler/firat/senaryo', (r) => { istek++; r.fulfill({ status: 400, json: { detail: 'Test: senaryo hesaplanamadı' } }) })
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/harita?secili=MUH')
  await expect.poll(() => istek).toBe(1)                      // temel (boş) senaryo isteği gitti ve hata aldı
  const bildirimler = page.getByTestId('bildirim')
  await expect(bildirimler).toHaveCount(1)
  await expect(bildirimler.first()).toContainText('Bina durumları hesaplanamadı')
  await expect(bildirimler.first()).toContainText('Harita renkleri güncel olmayabilir.')

  await page.locator('aside').getByRole('button', { name: 'Arızalı yap' }).first().click()
  await expect.poll(() => istek).toBe(2)
  const simHatasi = bildirimler.filter({ hasText: 'Test: senaryo hesaplanamadı' })
  await expect(simHatasi).toHaveCount(1)
  await expect(bildirimler.filter({ hasText: 'Bina durumları hesaplanamadı' })).toHaveCount(1)   // temel uyarı tekrarlanmadı

  // sekme değişince (simülasyon sürer) ve simülasyondan çıkınca aynı hatalar yeniden bildirilmez
  await page.getByRole('navigation', { name: 'Ekranlar' }).getByRole('link', { name: 'Mantıksal' }).click()
  await page.getByRole('button', { name: 'Simülasyondan çık' }).click()
  await page.waitForTimeout(800)
  await expect(simHatasi).toHaveCount(1)
  await expect(bildirimler.filter({ hasText: 'Bina durumları hesaplanamadı' })).toHaveCount(1)
})

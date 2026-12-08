// Uyarılar ekranı (P6b), okuma projesi (CSV, 8001/5174; hiçbir şey yazmaz).
// Beklenen değerler ekranda ya da testte hesaplanmaz; aynı uçtan (GET /uyarilar) alınır.
//   1. Gruplar ve başlıktaki sayılar = API'nin sayilar alanı; ipucu açılınca API'deki metin görünür
//   2. "Göster": SPOF cihazı → Mantıksal'da seçili; 20:1 binası → Harita'da seçili
//   3. Filtre (kural + kod araması) listeyi daraltır
//   4. Simülasyon açıkken liste aynı kalır ve "gerçek tasarımı gösterir" notu görünür
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8001/api'

test('uyarılar: gruplar, ipucu, Göster, filtre, simülasyon notu (firat, CSV)', async ({ page, request }) => {
  const beklenen = await (await request.get(`${API}/kampusler/firat/uyarilar`)).json()
  expect(beklenen.uyarilar.length).toBeGreaterThan(0)
  const toplam = beklenen.uyarilar.length

  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/uyarilar')

  // 1. gruplar ve sayılar
  await expect(page.getByTestId('uyari-sayimi')).toHaveText(`${toplam} uyarı, ${Object.keys(beklenen.sayilar).length} kural`)
  for (const [kural, sayi] of Object.entries(beklenen.sayilar)) {
    const grup = page.getByRole('region').filter({ has: page.locator(`code:text-is("${kural}")`) })
    await expect(grup.getByTestId('grup-sayisi')).toHaveText(String(sayi))
  }
  const spof = beklenen.uyarilar.find((u) => u.kural === 'SPOF')
  const spofSatiri = page.getByTestId('uyari-satiri').filter({ hasText: spof.mesaj })
  await spofSatiri.getByRole('button', { name: 'Nasıl düzeltirim?' }).click()
  await expect(spofSatiri).toContainText(spof.ipucu)

  // 2a. Göster → Mantıksal, seçili öğe panelde
  await spofSatiri.getByRole('link', { name: `${spof.oge} öğesini göster` }).click()
  await expect(page).toHaveURL(new RegExp(`/firat/mantiksal\\?secili=${spof.oge}$`))
  await expect(page.getByRole('complementary', { name: 'Seçili öğe' }).getByRole('heading', { name: spof.oge })).toBeVisible()

  // 2b. Göster → Harita (bina)
  const asim = beklenen.uyarilar.find((u) => u.kural === '20:1-asimi')
  await page.goto('/firat/uyarilar')
  await page.getByRole('link', { name: `${asim.oge} öğesini göster` }).click()
  await expect(page).toHaveURL(new RegExp(`/firat/harita\\?secili=${asim.oge}$`))
  await expect(page.locator('aside')).toContainText(asim.oge)

  // 3. filtre: kural + kod araması
  await page.goto('/firat/uyarilar')
  await page.getByLabel('Kural').selectOption('20:1-asimi')
  await expect(page.getByTestId('uyari-satiri')).toHaveCount(beklenen.sayilar['20:1-asimi'])
  await page.getByLabel('Kod ara').fill(asim.oge)
  await expect(page.getByTestId('uyari-satiri')).toHaveCount(1)
  await page.getByRole('button', { name: 'Filtreleri temizle' }).click()
  await expect(page.getByTestId('uyari-satiri')).toHaveCount(toplam)

  // 4. simülasyon açıkken: liste değişmez, not görünür (sekme değişince simülasyon sürer)
  await page.goto('/firat/mantiksal?secili=MUH-DS01')
  await page.getByRole('complementary', { name: 'Seçili öğe' }).getByRole('button', { name: 'Arıza simüle et' }).click()
  await expect(page.getByTestId('simulasyon-seridi')).toBeVisible()
  await page.getByRole('navigation', { name: 'Ekranlar' }).getByRole('link', { name: 'Uyarılar' }).click()
  await expect(page.getByTestId('uyari-sim-notu')).toContainText('kayıtlı (gerçek) tasarımı gösterir')
  await expect(page.getByTestId('uyari-sayimi')).toHaveText(`${toplam} uyarı, ${Object.keys(beklenen.sayilar).length} kural`)
  await page.screenshot({ path: 'test-sonuclari/1440-uyarilar-simulasyon.png' })
})

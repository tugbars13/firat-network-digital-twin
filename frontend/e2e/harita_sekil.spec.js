// Harita'da gerçek bina şekilleri ve kampüs sınırı (13 Aralık, ADR-034). firat, CSV (okuma projesi); hiçbir şey yazmaz.
//   1. Fırat'ın 20 binasının hepsinin şekli var: 20 çokgen (path.bina-sekli), nokta işareti yok; her bina tek SVG yolu.
//   2. Şekle tıklayınca bina seçilir: adres ?secili=KOD, panelde binanın adı; seçili şeklin kenarı kalın.
//   3. Fırat'ın sınırı bilinmiyor (API 404): yeşil çizgi yok. Sınır yanıtı (yalnız bu testte, kurgusal bir kare)
//      gelince yeşil çizgi çizilir ve lejantta görünür; OSM zemini kapalıyken de "OpenStreetMap" atfı görünür.
import { expect, test } from '@playwright/test'

const API = 'http://127.0.0.1:8001/api/kampusler/firat'

// Öğenin ekrandaki kutusu iki ölçüm arasında değişmeyene kadar bekler (Leaflet fitBounds animasyonu)
async function kararliKutu(oge) {
  let onceki = null
  let kutu = null
  await expect.poll(async () => {
    kutu = await oge.boundingBox()
    const ayni = onceki && kutu && Math.abs(onceki.x - kutu.x) < 0.5 && Math.abs(onceki.width - kutu.width) < 0.5
    onceki = kutu
    return !!ayni
  }, { intervals: [250] }).toBe(true)
  return kutu
}

test('harita: 20 bina şekil olarak çizilir, şekle tıklayınca seçilir', async ({ page, request }) => {
  const binalar = await (await request.get(`${API}/binalar`)).json()
  await page.goto('/firat/harita')
  const sekiller = page.locator('path.bina-sekli')
  await expect(sekiller).toHaveCount(binalar.length)
  await expect(page.locator('.sekilsiz-isaret')).toHaveCount(0)
  await expect(page.locator('path.bina-isaret:not(.bina-sekli)')).toHaveCount(0)     // şekli olan binada nokta yok
  for (const kod of ['MUH', 'KUT', 'TEK']) await expect(page.locator(`path.bina-${kod}`)).toHaveCount(1)
  await expect(page.locator('.lejant')).toContainText('Bina şekli')
  await expect(page.locator('.kampus-siniri')).toHaveCount(0)                         // Fırat'ın sınırı yok (404)
  // KUT, TEK, EGT OSM şekli: zemin kapalıyken de atıf
  await expect(page.locator('.leaflet-control-attribution')).toContainText('OpenStreetMap')

  const kut = binalar.find((b) => b.kod === 'KUT')
  // KUT'un şekli L biçimli: kutunun ortası binanın dışında kalır; L'nin dikey kolunun içine tıklanır (sol alt).
  // Kutu, açılıştaki yakınlaşma animasyonu bitince ölçülür (animasyonda ölçülen kutu tıklama anında küçülmüş olur)
  const kutu = await kararliKutu(page.locator('path.bina-KUT'))
  await page.locator('path.bina-KUT').click({ position: { x: kutu.width * 0.2, y: kutu.height * 0.8 } })
  await expect(page).toHaveURL(/\/firat\/harita\?secili=KUT$/)
  await expect(page.getByRole('complementary').getByRole('heading', { name: kut.ad })).toBeVisible()
  await expect(page.locator('path.bina-KUT')).toHaveAttribute('stroke-width', '3.5')
  await page.screenshot({ path: 'test-sonuclari/harita-sekiller.png' })
})

test('harita: sınırı olan kampüste yeşil sınır çizgisi ve lejant', async ({ page }) => {
  // Kurgusal sınır (gerçek OSM verisi değil): Fırat binalarını çevreleyen bir dikdörtgen; yalnız çizimi sınar
  const halka = [[39.18, 38.67], [39.21, 38.67], [39.21, 38.69], [39.18, 38.69], [39.18, 38.67]]
  await page.route('**/api/kampusler/firat/sinir', (r) => r.fulfill({
    json: { type: 'Feature', properties: { kaynak: 'test' }, geometry: { type: 'Polygon', coordinates: [halka] } } }))
  await page.goto('/firat/harita')
  const sinir = page.locator('path.kampus-siniri')
  await expect(sinir).toHaveCount(1)
  await expect(sinir).toHaveAttribute('stroke', '#22C55E')
  await expect(sinir).toHaveAttribute('fill', 'none')
  await expect(page.locator('.lejant')).toContainText('Kampüs sınırı (OSM)')
})

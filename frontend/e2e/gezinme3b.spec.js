// 3B gezinme (ADR-037), Fırat (okuma projesi, CSV; hiçbir şey yazmaz): sol sürükle → kaydırma (açı değişmez),
// tekerlek → imlece yakınlaşma (mesafe azalır), "Görünümü sıfırla" → açılış görünümü, ipucu kapanır ve hatırlanır.
// Kamera durumu sahne kabının data-kamera niteliğinden okunur: "hedefX,hedefZ,mesafe,eğim" (HaritaKontrolleri.jsx).
import { expect, test } from '@playwright/test'

const kamera = async (page) => {
  const d = await page.locator('.harita[data-kamera]').getAttribute('data-kamera')
  const [x, z, mesafe, egim] = d.split(',').map(Number)
  return { x, z, mesafe, egim }
}
// Uçuş ve sönümleme bitene kadar bekle: art arda ÜÇ okuma (1,2 sn arayla) aynıysa sabittir. Nitelik her 6 karede
// yazılır; başsız tarayıcıda kare hızı düşük olabildiği için kısa aralıklı iki okuma uçuş sürerken de aynı çıkabiliyordu.
const sabitle = async (page) => {
  // Sahne ilk açılışta nitelik ilk karelerden sonra yazılır (makine yüklüyken 10 sn'yi aşabiliyor: eylem sınırı)
  await expect(page.locator('.harita[data-kamera]')).toHaveCount(1, { timeout: 30000 })
  const okumalar = []
  await expect.poll(async () => {
    okumalar.push(await page.locator('.harita[data-kamera]').getAttribute('data-kamera'))
    const son = okumalar.slice(-3)
    return son.length === 3 && son.every((d) => d === son[0])
  }, { timeout: 40000, intervals: [1200] }).toBe(true)
  return kamera(page)
}

test('3B gezinme: sürükle kaydırır, tekerlek imlece yakınlaşır, Sıfırla geri getirir, ipucu hatırlanır', async ({ page }) => {
  test.setTimeout(180_000)   // dört kez kameranın durmasını bekler (sabitle); başsız tarayıcıda kare hızı düşük
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/3b')
  const ipucu = page.locator('.gezinme-ipucu')
  await expect(ipucu).toContainText('Sürükle: kaydır')
  const acilis = await sabitle(page)
  expect(acilis.egim).toBeLessThanOrEqual(75.5)

  const tuval = page.locator('.harita canvas')
  const k = await tuval.boundingBox()
  const cx = k.x + k.width * 0.45, cy = k.y + k.height * 0.6
  // Sol sürükle: kaydırma. Bakış noktası yer değiştirir, mesafe ve eğim aynı kalır (döndürme yok)
  await page.mouse.move(cx, cy)
  await page.mouse.down()
  await page.mouse.move(cx - 160, cy - 60, { steps: 12 })
  await page.mouse.up()
  const kaydi = await sabitle(page)
  expect(Math.hypot(kaydi.x - acilis.x, kaydi.z - acilis.z)).toBeGreaterThan(20)
  expect(kaydi.egim).toBeCloseTo(acilis.egim, 0)
  expect(kaydi.mesafe / acilis.mesafe).toBeGreaterThan(0.97)
  expect(kaydi.mesafe / acilis.mesafe).toBeLessThan(1.03)

  // Tekerlek: imleç ekranın sağ üstünde; yakınlaşma, bakış noktasını imlece doğru da kaydırır
  await page.mouse.move(k.x + k.width * 0.7, k.y + k.height * 0.35)
  for (let i = 0; i < 4; i++) await page.mouse.wheel(0, -100)
  const yakin = await sabitle(page)
  expect(yakin.mesafe).toBeLessThan(kaydi.mesafe * 0.6)
  expect(Math.hypot(yakin.x - kaydi.x, yakin.z - kaydi.z)).toBeGreaterThan(5)

  // Görünümü sıfırla: açılıştaki bakış noktası ve mesafe
  await page.getByRole('button', { name: 'Görünümü sıfırla' }).click()
  const sifir = await sabitle(page)
  expect(Math.abs(sifir.mesafe - acilis.mesafe) / acilis.mesafe).toBeLessThan(0.03)
  expect(Math.hypot(sifir.x - acilis.x, sifir.z - acilis.z)).toBeLessThan(5)

  // İpucu kapanır ve yeniden açılışta gelmez (localStorage)
  await page.getByRole('button', { name: 'İpucunu kapat' }).click()
  await expect(ipucu).toHaveCount(0)
  await page.reload()
  await expect(page.locator('.harita[data-kamera]')).toBeVisible()
  await expect(ipucu).toHaveCount(0)
})

// 14 Aralık: 3B'de hatta tek tık hattı SEÇER (panelde bilgisi), simülasyon başlatmaz; çift tık da yalnız seçer (uçuş yok).
// Koparma paneldeki "Arıza simüle et" düğmesiyle (Mantıksal P4 ile aynı). Hazır senaryo düğmeleri eskisi gibi.
// Hattın ekrandaki yeri sahne kabının hatEkranKonumlari() test kancasından okunur (Sahne3B.jsx: HatEkrani).
test('3B hat: tık seçer (simülasyon yok), çift tık uçmaz, "Arıza simüle et" koparır, hazır senaryo çalışır', async ({ page }) => {
  test.setTimeout(180_000)   // üç kez kameranın durmasını bekler (sabitle); başsız tarayıcıda kare hızı düşük
  await page.setViewportSize({ width: 1440, height: 900 })
  await page.goto('/firat/3b')
  const acilis = await sabitle(page)
  const tuval = page.locator('.harita canvas')
  const k = await tuval.boundingBox()
  const serit = page.getByTestId('simulasyon-seridi')
  const hatPaneli = page.getByRole('region', { name: 'Seçili hat' })

  // Tuvalin ortasına yakın hatlar sırayla denenir: bir hattın tepesi başka bir hattın arkasında kalabilir
  const konumlar = await page.locator('.harita[data-kamera]').evaluate((el) => el.hatEkranKonumlari?.() ?? [])
  const adaylar = konumlar.filter((h) => h.x > 80 && h.x < k.width - 80 && h.y > 80 && h.y < k.height - 80)
    .sort((a, b) => Math.hypot(a.x - k.width / 2, a.y - k.height / 2) - Math.hypot(b.x - k.width / 2, b.y - k.height / 2))
  expect(adaylar.length).toBeGreaterThan(0)
  let secilen = null
  for (const h of adaylar.slice(0, 8)) {
    await page.mouse.click(k.x + h.x, k.y + h.y)
    // seçim adrese ve panele bir sonraki çizimde yansır: kısa bekle
    if (await hatPaneli.waitFor({ timeout: 1500 }).then(() => true, () => false)) { secilen = h; break }
  }
  expect(secilen, 'hiçbir hatta tıklanamadı').not.toBeNull()
  const kod = new URL(page.url()).searchParams.get('secili')
  await expect(hatPaneli).toContainText(kod)
  await expect(serit).toHaveCount(0)                                   // tık simülasyon başlatmadı
  await expect(page.getByRole('button', { name: 'Hepsini onar' })).toHaveCount(0)
  const tikSonrasi = await sabitle(page)
  expect(Math.abs(tikSonrasi.mesafe - acilis.mesafe) / acilis.mesafe).toBeLessThan(0.03)   // kamera oynamadı

  // Çift tık: yalnız seçer; uçuş yok, simülasyon yok
  await page.mouse.dblclick(k.x + secilen.x, k.y + secilen.y)
  const ciftSonrasi = await sabitle(page)
  expect(Math.abs(ciftSonrasi.mesafe - tikSonrasi.mesafe) / tikSonrasi.mesafe).toBeLessThan(0.03)
  expect(Math.hypot(ciftSonrasi.x - tikSonrasi.x, ciftSonrasi.z - tikSonrasi.z)).toBeLessThan(5)
  await expect(hatPaneli).toBeVisible()
  await expect(serit).toHaveCount(0)

  // Panel düğmesi: simülasyon başlar, hat kopuk; ikinci düğme onarır
  await hatPaneli.getByRole('button', { name: 'Arıza simüle et' }).click()
  await expect(serit).toBeVisible()
  const panel = page.getByRole('complementary', { name: 'Arıza senaryosu ve bina bilgisi' })
  await expect(panel.getByRole('button', { name: new RegExp(`✂ ${kod}`) })).toBeVisible()
  await hatPaneli.getByRole('button', { name: 'Kabloyu onar' }).click()
  await expect(serit).toHaveCount(0)

  // Hazır senaryo düğmeleri eskisi gibi
  await page.getByRole('button', { name: /dağıtım switch'i \(MUH-DS01\) arızası/ }).click()
  await expect(serit).toBeVisible()
  await page.getByRole('button', { name: 'Hepsini onar' }).click()
  await expect(serit).toHaveCount(0)
})

// Etiket testlerinin ortak okuyucuları (ADR-045). 2B: DOM; 3B: sahnenin yazdığı data- nitelikleri (canvas içi DOM'da yok).
// Kutu: [kod, orta x, orta y, genişlik, yükseklik], px.

export const kutular2B = (page) => page.evaluate(() => [...document.querySelectorAll('.bina-etiketi')]
  .filter((e) => getComputedStyle(e).visibility === 'visible')
  .map((e) => { const k = e.getBoundingClientRect(); return [e.dataset.kod, k.x + k.width / 2, k.y + k.height / 2, k.width, k.height] }))

export const kutular3B = async (page) => JSON.parse((await page.locator('.harita[data-zemin]').getAttribute('data-etiket-kutulari')) ?? '[]')

export const kodlari = (kutular) => kutular.map((k) => k[0]).sort()

/** Genel görünümde adı hep okunması gereken binalar: çekirdek ve dağıtım (Fırat ve firat-osm'de aynı kodlar). */
export const OMURGA = ['BIDB', 'MUH', 'REK', 'TEK']

/** Üst üste binen çiftler: ["MUH × B300", ...] */
export const ustUste = (kutular) => kutular.flatMap((a, i) => kutular.slice(i + 1)
  .filter((b) => Math.abs(a[1] - b[1]) < (a[3] + b[3]) / 2 && Math.abs(a[2] - b[2]) < (a[4] + b[4]) / 2).map((b) => `${a[0]} × ${b[0]}`))

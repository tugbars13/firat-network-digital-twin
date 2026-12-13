// 3B zemini (Seviye 2, 14 Aralık): backend'in /zemin GeoJSON'u (OSM: yol, yeşil alan, orman, saha, otopark, su) →
// yerel metrede çizilebilir katmanlar. Saf JS: React ve three.js yok (Vitest ile sınanır). Çizim Sahne3B/Zemin.jsx'te.
//
// Neden ayrı dosya? Şerit (yol) üçgenlemesi ve ağaç yerleşimi geometri hesabıdır; bileşende kalırsa sınanamaz.

// Çizim sırası (alttan üste). Backend'in properties.siniflar'ı ile aynı; o yoksa bu kullanılır.
export const ZEMIN_SIRASI = ['yesil', 'orman', 'saha', 'otopark', 'su', 'yol']

// Lejant adları
export const ZEMIN_ADI = {
  yesil: 'Yeşil alan', orman: 'Orman', saha: 'Spor sahası', otopark: 'Otopark', su: 'Su', yol: 'Yol',
}

/**
 * GeoJSON zemin → { sinif: { alanlar: [[dış, ...delikler]], seritler: [{ noktalar, genislik }] } } (yerel metre).
 * donustur: [boylam, enlem] halkası/çizgisi → [[doğu, kuzey], ...] (Sahne3B: halkaYerelMetre; kapanış tekrarı atılır).
 * Bilinmeyen sınıf ve bozuk geometri atlanır (zemin yalnız görüntü; bir öğe sahneyi düşürmemeli).
 *
 * Örnek: zeminKatmanlari({features: [{properties: {sinif: 'yol', genislik: 6}, geometry: {type: 'LineString',
 *        coordinates: [[0,0],[0.001,0]]}}]}, f).yol.seritler.length → 1
 */
export function zeminKatmanlari(zemin, donustur) {
  const siniflar = zemin?.properties?.siniflar ?? ZEMIN_SIRASI
  const katman = Object.fromEntries(siniflar.map((s) => [s, { alanlar: [], seritler: [] }]))
  for (const f of zemin?.features ?? []) {
    const k = katman[f?.properties?.sinif]
    const g = f?.geometry
    if (!k || !g) continue
    if (g.type === 'LineString' && g.coordinates?.length >= 2) {
      k.seritler.push({ noktalar: donustur(g.coordinates), genislik: Number(f.properties.genislik) || 4 })
    } else if (g.type === 'Polygon' && g.coordinates?.[0]?.length >= 4) {
      k.alanlar.push(g.coordinates.map((h) => donustur(h)).filter((h) => h.length >= 3))
    }
  }
  return katman
}

/**
 * Çizgiyi `genislik` metrelik şeride çevirir: düz [x, y, x, y, ...] üçgen köşeleri (her segment 2 üçgen).
 * Eklemlerde "miter" (iki kenarın kesiştiği nokta) kullanılır ki şerit kırılmadan dönsün; çok dar açıda miter
 * sınırlanır (genişliğin 2 katı) ki sivri bir diken oluşmasın. Ardışık aynı noktalar atılır.
 *
 * Örnek: seritUcgenleri([[0,0],[10,0]], 2) → 12 sayı (2 üçgen): y = ±1 kenarları
 */
export function seritUcgenleri(noktalar, genislik) {
  const p = noktalar.filter((n, i) => i === 0 || n[0] !== noktalar[i - 1][0] || n[1] !== noktalar[i - 1][1])
  if (p.length < 2) return []
  const yari = genislik / 2
  const normal = (a, b) => {
    const dx = b[0] - a[0], dy = b[1] - a[1], l = Math.hypot(dx, dy)
    return [-dy / l, dx / l]
  }
  const kenar = p.map((n, i) => {
    let nx, ny, olcek = yari
    if (i === 0) [nx, ny] = normal(p[0], p[1])
    else if (i === p.length - 1) [nx, ny] = normal(p[i - 1], p[i])
    else {
      const [ax, ay] = normal(p[i - 1], p[i]), [bx, by] = normal(p[i], p[i + 1])
      const mx = ax + bx, my = ay + by, ml = Math.hypot(mx, my)
      if (ml < 1e-6) [nx, ny] = [ax, ay]          // geri dönüş: miter tanımsız, önceki normal
      else {
        nx = mx / ml; ny = my / ml
        const cos = nx * ax + ny * ay
        olcek = Math.min(yari / Math.max(cos, 1e-6), genislik * 2)
      }
    }
    return [[n[0] + nx * olcek, n[1] + ny * olcek], [n[0] - nx * olcek, n[1] - ny * olcek]]
  })
  const cikti = []
  for (let i = 0; i < p.length - 1; i++) {
    const [a1, a2] = kenar[i], [b1, b2] = kenar[i + 1]
    cikti.push(...a1, ...a2, ...b1, ...b1, ...a2, ...b2)
  }
  return cikti
}

/** Halkanın alanı (m², işaretsiz; shoelace). */
export function halkaAlani(h) {
  let s = 0
  for (let i = 0, j = h.length - 1; i < h.length; j = i++) s += h[j][0] * h[i][1] - h[i][0] * h[j][1]
  return Math.abs(s) / 2
}

// Ağaç yoğunluğu (görsel tercih): orman her 250 m²'ye bir, yeşil alan her 1500 m²'ye bir ağaç; toplam üst sınır
// performans içindir (instancing ile 600 ağaç tek çizim; ölçüm M5'te 60 fps).
export const AGAC_YOGUNLUGU = { orman: 1 / 250, yesil: 1 / 1500 }
export const AGAC_UST_SINIRI = 600

/**
 * Ağaç sayısını alanlara dağıtır: { sinif: [[alanIndeksi, adet], ...] }. Toplam AGAC_UST_SINIRI'nı aşarsa hepsi
 * aynı oranda azaltılır (büyük orman küçük parkları silmesin diye her alanda en az 1, alan 200 m²'den büyükse).
 */
export function agacDagilimi(katmanlar, ustSinir = AGAC_UST_SINIRI) {
  const ham = []
  for (const [sinif, yogunluk] of Object.entries(AGAC_YOGUNLUGU)) {
    ;(katmanlar[sinif]?.alanlar ?? []).forEach((a, i) => {
      const alan = halkaAlani(a[0]) - a.slice(1).reduce((s, h) => s + halkaAlani(h), 0)
      if (alan > 200) ham.push([sinif, i, alan * yogunluk])
    })
  }
  const toplam = ham.reduce((s, [, , n]) => s + n, 0)
  const oran = toplam > ustSinir ? ustSinir / toplam : 1
  const sonuc = {}
  for (const [sinif, i, n] of ham) (sonuc[sinif] ??= []).push([i, Math.max(1, Math.floor(n * oran))])
  return sonuc
}

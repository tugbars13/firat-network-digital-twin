// alan/zemin3b.js: 3B zemin katmanları, yol şeridi üçgenlemesi, ağaç dağılımı (Seviye 2, 14 Aralık). Uydurma veri.
import { describe, expect, it } from 'vitest'
import { AGAC_UST_SINIRI, ZEMIN_SIRASI, agacDagilimi, halkaAlani, seritUcgenleri, zeminKatmanlari } from './zemin3b.js'

const kimlik = (h) => h.map(([x, y]) => [x * 1000, y * 1000])   // derece → "metre" (testte basit ölçek)
const ZEMIN = {
  type: 'FeatureCollection',
  properties: { siniflar: ZEMIN_SIRASI, kutu: [0, 0, 0.01, 0.01] },
  features: [
    { properties: { sinif: 'yesil' }, geometry: { type: 'Polygon', coordinates: [[[0, 0], [0.1, 0], [0.1, 0.1], [0, 0.1], [0, 0]]] } },
    { properties: { sinif: 'yol', genislik: 6 }, geometry: { type: 'LineString', coordinates: [[0, 0], [0.01, 0]] } },
    { properties: { sinif: 'bilinmeyen' }, geometry: { type: 'Polygon', coordinates: [[[0, 0], [1, 0], [1, 1], [0, 0]]] } },
    { properties: { sinif: 'su' }, geometry: null },
  ],
}

describe('zeminKatmanlari', () => {
  const k = zeminKatmanlari(ZEMIN, kimlik)
  it('sınıflara ayırır, bilinmeyen ve bozuk öğeyi atlar', () => {
    expect(Object.keys(k)).toEqual(ZEMIN_SIRASI)
    expect(k.yesil.alanlar).toHaveLength(1)
    expect(k.yol.seritler).toEqual([{ noktalar: [[0, 0], [10, 0]], genislik: 6 }])
    expect(k.su.alanlar).toHaveLength(0)
  })
  it('zemin yoksa boş katmanlar', () => {
    expect(zeminKatmanlari(null, kimlik).yol).toEqual({ alanlar: [], seritler: [] })
  })
})

describe('seritUcgenleri', () => {
  it('düz çizgi: 2 üçgen, kenarlar ±genişlik/2', () => {
    const u = seritUcgenleri([[0, 0], [10, 0]], 2)
    expect(u).toHaveLength(12)
    const ys = u.filter((_, i) => i % 2 === 1)
    expect(Math.max(...ys)).toBeCloseTo(1); expect(Math.min(...ys)).toBeCloseTo(-1)
  })
  it('dik dönüşte miter köşesi genişliği korur (√2 × yarı genişlik), sivri açıda sınırlanır', () => {
    const u = seritUcgenleri([[0, 0], [10, 0], [10, 10]], 2)
    expect(u).toHaveLength(24)
    const k = []
    for (let i = 0; i < u.length; i += 2) k.push([u[i], u[i + 1]])
    const koseye = k.map(([x, y]) => Math.hypot(x - 10, y))
    expect(Math.max(...koseye.filter((d) => d < 3))).toBeCloseTo(Math.SQRT2)
    const sivri = seritUcgenleri([[0, 0], [10, 0], [0, 0.01]], 2)
    for (let i = 0; i < sivri.length; i += 2) expect(Math.hypot(sivri[i] - 10, sivri[i + 1])).toBeLessThan(10 + 4.01)
  })
  it('tek nokta ya da tekrarlı noktalar → boş', () => {
    expect(seritUcgenleri([[1, 1], [1, 1]], 3)).toEqual([])
  })
})

describe('ağaç dağılımı', () => {
  it('alan × yoğunluk; delik düşülür; küçük alan (≤ 200 m²) ağaçsız', () => {
    expect(halkaAlani([[0, 0], [10, 0], [10, 10], [0, 10]])).toBe(100)
    const kat = {
      orman: { alanlar: [[[[0, 0], [100, 0], [100, 100], [0, 100]], [[10, 10], [60, 10], [60, 60], [10, 60]]]] },
      yesil: { alanlar: [[[[0, 0], [10, 0], [10, 10], [0, 10]]], [[[0, 0], [300, 0], [300, 50], [0, 50]]]] },
    }
    expect(agacDagilimi(kat)).toEqual({ orman: [[0, 30]], yesil: [[1, 10]] })
  })
  it('üst sınır aşılırsa oranla azaltılır, her alanda en az 1', () => {
    const buyuk = { orman: { alanlar: [[[[0, 0], [2000, 0], [2000, 2000], [0, 2000]]], [[[0, 0], [15, 0], [15, 15], [0, 15]]]] } }
    const d = agacDagilimi(buyuk)
    expect(d.orman[0][1]).toBeLessThanOrEqual(AGAC_UST_SINIRI)
    expect(d.orman[1][1]).toBe(1)
  })
})

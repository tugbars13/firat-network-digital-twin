import { describe, expect, it } from 'vitest'
import { binaPoligonlari, geometriPoligonlari, haritaPoligonu, osmSekliVar } from './harita_sekli.js'

const kare = (x, y, k = 0.001) => [[x, y], [x + k, y], [x + k, y + k], [x, y + k], [x, y]]

describe('bina şekli → Leaflet çokgeni', () => {
  it('parçalar [enlem, boylam] sırasına çevrilir; her parça bir poligon (tek bina = tek çoklu poligon)', () => {
    const f = { properties: { kod: 'MUH', parcalar: [{ d_poligon: kare(39, 38) }, { d_poligon: kare(39.01, 38) }] } }
    const p = haritaPoligonu(f)
    expect(p).toHaveLength(2)
    expect(p[0][0][1]).toEqual([38, 39.001])
    expect(p[1][0][0]).toEqual([38, 39.01])
  })
  it('avlu (delik) dış halkanın arkasına eklenir', () => {
    const f = { properties: { parcalar: [{ d_poligon: kare(39, 38, 0.004), delik: [kare(39.001, 38.001)] }] } }
    expect(haritaPoligonu(f)[0]).toHaveLength(2)
  })
  it('parça yoksa geometriden; bozuk halka atlanır', () => {
    expect(haritaPoligonu({ properties: {}, geometry: { type: 'Polygon', coordinates: [kare(1, 2)] } })[0][0][0]).toEqual([2, 1])
    expect(haritaPoligonu({ properties: { parcalar: [{ d_poligon: [[1, 2], [3, 4]] }] } })).toEqual([])
    expect(geometriPoligonlari({ type: 'MultiPolygon', coordinates: [[kare(1, 2)], [kare(3, 4)]] })).toHaveLength(2)
    expect(geometriPoligonlari({ type: 'Point', coordinates: [1, 2] })).toBeNull()
  })
})

describe('kampüsün şekil listesi', () => {
  it('koda göre; şekilsiz ya da boş şekil listede yok; 404 (null) → boş', () => {
    const sekiller = { features: [{ properties: { kod: 'A', parcalar: [{ d_poligon: kare(1, 2) }] } },
      { properties: { kod: 'B', parcalar: [] }, geometry: null }] }
    expect(Object.keys(binaPoligonlari(sekiller))).toEqual(['A'])
    expect(binaPoligonlari(null)).toEqual({})
  })
  it('OSM kaynaklı şekil varsa atıf gerekir', () => {
    expect(osmSekliVar({ features: [{ properties: { kaynak: 'temsilî (tür şablonu)' } }] })).toBe(false)
    expect(osmSekliVar({ features: [{ properties: { kaynak: 'OpenStreetMap' } }] })).toBe(true)
    expect(osmSekliVar(null)).toBe(false)
  })
})

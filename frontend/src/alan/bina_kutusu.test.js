import { describe, expect, it } from 'vitest'
import { enlemBoylamMetre } from './geo.js'
import { KAT_YUKSEKLIGI_M, KUTU_KAYNAGI, KUTU_KENAR_M, kutuSekli } from './bina_kutusu.js'

describe('şekilsiz binanın 3B kutusu (ADR-029)', () => {
  const bina = { kod: 'SPR', ad: 'Spor salonu', kat: 2, enlem: 38.676, boylam: 39.201 }
  it('yükseklik kat × 3,5 m; kaynak "şekilsiz (kutu)"', () => {
    const f = kutuSekli(bina)
    expect(f.properties.yukseklik_m).toBe(2 * KAT_YUKSEKLIGI_M)
    expect(f.properties.parcalar[0].yukseklik_m).toBe(7)
    expect(f.properties).toMatchObject({ kod: 'SPR', kaynak: KUTU_KAYNAGI, sablon: 'KUTU' })
  })
  it('taban binanın noktasını ortalayan ~24 m kare, kapalı halka', () => {
    const halka = kutuSekli(bina).properties.parcalar[0].d_poligon
    expect(halka).toHaveLength(5)
    expect(halka[4]).toEqual(halka[0])
    const m = halka.map(([lon, lat]) => enlemBoylamMetre(lat, lon, bina))
    expect(m[1][0] - m[0][0]).toBeCloseTo(KUTU_KENAR_M, 1)       // doğu–batı kenarı
    expect(m[2][1] - m[1][1]).toBeCloseTo(KUTU_KENAR_M, 1)       // kuzey–güney kenarı
    expect((m[0][0] + m[2][0]) / 2).toBeCloseTo(0, 6)            // merkez = bina noktası
    expect((m[0][1] + m[2][1]) / 2).toBeCloseTo(0, 6)
  })
  it('geometri ile 3B parçası aynı halka; kat bilinmiyorsa 1 kat', () => {
    const f = kutuSekli({ ...bina, kat: null })
    expect(f.geometry.coordinates[0]).toEqual(f.properties.parcalar[0].d_poligon)
    expect(f.properties.yukseklik_m).toBe(KAT_YUKSEKLIGI_M)
  })
})

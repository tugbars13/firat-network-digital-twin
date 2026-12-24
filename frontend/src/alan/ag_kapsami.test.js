// ADR-035: ağ kapsamı ve haritadan (Overture) gelen kampüsün arayüz kararları. Uydurma kayıtlar; gerçek veri yok.
import { describe, expect, it } from 'vitest'
import { kapsamdaMi } from './ag_kapsami.js'
import { gercekSekilMi } from './sahne3b.js'
import { osmSekliVar, overtureAtfi, overtureAtifMetni } from './harita_sekli.js'
import { binaDegisenAlanlar, binaGovdesi } from './harita_duzenleme.js'
import { mantiksalGorunum } from './yerlesim.js'

const OV_ATIF = '© OpenStreetMap katkıcıları, Overture Maps Foundation (2026-11-18.0); Microsoft ML Buildings, ODbL-1.0'
const ov = (kod, kaynak) => ({ properties: { kod, kaynak, overture: `ov-${kod}`, gercek: true, atif: OV_ATIF } })

describe('kapsamdaMi', () => {
  it('alan yoksa kapsamda (Fırat), yalnız false kapsam dışı', () => {
    expect(kapsamdaMi({ kod: 'MUH' })).toBe(true)
    expect(kapsamdaMi({ kod: 'B1', ag_kapsaminda: true })).toBe(true)
    expect(kapsamdaMi({ kod: 'B2', ag_kapsaminda: false })).toBe(false)
  })
})

describe('gerçek şekil (3B ölçek)', () => {
  it('Overture şekli (Microsoft dahil) gerçek; OSM gerçek; temsilî değil', () => {
    expect(gercekSekilMi(ov('B1', 'Microsoft ML Buildings'))).toBe(true)
    expect(gercekSekilMi({ properties: { kaynak: 'OpenStreetMap' } })).toBe(true)
    expect(gercekSekilMi({ properties: { kaynak: 'temsilî', sablon: 'KUTU' } })).toBe(false)
  })
})

describe('Overture atfı', () => {
  it('sürüm ve kaynak veri setleri şekillerden okunur', () => {
    const a = overtureAtfi({ features: [ov('B1', 'Microsoft ML Buildings'), ov('B2', 'OpenStreetMap'), ov('B3', 'OpenStreetMap')] })
    expect(a).toEqual({ surum: '2026-11-18.0', kaynaklar: ['Microsoft ML Buildings', 'OpenStreetMap'] })
    expect(overtureAtifMetni(a)).toBe('Overture Maps Foundation (2026-11-18.0): Microsoft ML Buildings, OpenStreetMap; ODbL')
  })
  it('Overture şekli yoksa null; Overture varsa OSM atfı da gerekir (verisi OSM içerir)', () => {
    expect(overtureAtfi({ features: [{ properties: { kaynak: 'OpenStreetMap' } }] })).toBeNull()
    expect(overtureAtfi(null)).toBeNull()
    expect(overtureAtifMetni(null)).toBe('')
    expect(osmSekliVar({ features: [ov('B1', 'Microsoft ML Buildings')] })).toBe(true)
  })
})

describe('form gövdesi: ağ kapsamı', () => {
  it('düzenlemede yalnız değişince gider; alan yoksa kapsamda sayılır', () => {
    const eski = { ad: 'Adsız yapı', tur: 'Belirsiz', kat: 2, kullanici: 0, ag_kapsaminda: false }
    expect(binaDegisenAlanlar(eski, { ...eski, ag_kapsaminda: true })).toEqual({ ag_kapsaminda: true })
    expect(binaDegisenAlanlar(eski, { ...eski })).toEqual({})
    const firat = { ad: 'Mühendislik', tur: 'Fakülte', kat: 5, kullanici: 900 }
    expect(binaDegisenAlanlar(firat, { ...firat, ag_kapsaminda: true })).toEqual({})
  })
  it('eklemede yalnız kapsam dışı seçilirse gider (varsayılan kapsamda)', () => {
    const yer = { enlem: 38.6, boylam: 39.2 }
    expect(binaGovdesi({ kod: 'spr', ag_kapsaminda: true }, yer)).toEqual({ kod: 'SPR', ...yer })
    expect(binaGovdesi({ kod: 'spr', ag_kapsaminda: false }, yer)).toEqual({ kod: 'SPR', ag_kapsaminda: false, ...yer })
  })
})

describe('Mantıksal: kapsam dışı bina grup olarak çizilmez', () => {
  it('kapsamdaki boş bina grup, kapsam dışı yok', () => {
    const binalar = [{ kod: 'A', bolge: 'Orta', boylam: 39, ap: 0 }, { kod: 'B', bolge: 'Orta', boylam: 39, ap: 0, ag_kapsaminda: false }]
    const g = mantiksalGorunum(binalar, [], [])
    expect(g.nodes.map((n) => n.id)).toEqual(['grup:A'])          // süzgeçsiz: ['grup:A', 'grup:B']
  })
})

import { expect, it } from 'vitest'
import { BOS_SIMULASYON, binaDurumu, simKenarStili, simulasyonAktif, simulasyonGorunumu, simulasyonIndirgeyici as f, simulasyonOzeti } from './simulasyon.js'
import { DURUM_RENK } from '../tasarim/renkler.js'

it('cihaz ve hat aç/kapa; hazır senaryo; sıfırla', () => {
  let d = f(BOS_SIMULASYON, { tur: 'cihaz', kod: 'X-DS01' })
  d = f(d, { tur: 'hat', kod: 'L1' })
  expect(d).toEqual({ arizali: ['X-DS01'], kopan: ['L1'] })
  expect(f(d, { tur: 'cihaz', kod: 'X-DS01' }).arizali).toEqual([])          // ikinci tıklama onarır
  expect(f(d, { tur: 'senaryo', cihaz: ['A', 'B'], hat: [] })).toEqual({ arizali: ['A', 'B'], kopan: [] })
  expect(f(d, { tur: 'sifirla' })).toBe(BOS_SIMULASYON)
  expect(f(d, { tur: 'bilinmeyen' })).toBe(d)
})

it('bina durumu: sonuç yoksa ayakta', () => {
  expect(binaDurumu(null, 'MUH')).toBe('ayakta')
  expect(binaDurumu({ bina_durumu: { MUH: 'cevrimdisi' } }, 'MUH')).toBe('cevrimdisi')
})

it('bina durumu: ayakta + yedege_gecen → yedekte; kısmi/çevrimdışı öne geçer', () => {
  const sonuc = { bina_durumu: { TEK: 'ayakta', MUH: 'kismi', SAG: 'cevrimdisi' }, yedege_gecen_binalar: ['TEK', 'MUH'] }
  expect(binaDurumu(sonuc, 'TEK')).toBe('yedekte')
  expect(binaDurumu(sonuc, 'MUH')).toBe('kismi')
  expect(binaDurumu(sonuc, 'SAG')).toBe('cevrimdisi')
})

// Küçük görünüm: dağıtım DS (arızalı), açık bina A (iki switch; AS2 kopuk), kapalı bina B (çevrimdışı), kapalı bina C
// (yedeğe geçti), D (etkisiz). Kenarlar: DS–A (arızalı cihaza giden), L9 yedek (devrede), L5 kopuk (kullanıcı kopardı)
const NODES = [
  { id: 'DS', type: 'cihaz' },
  { id: 'grup:A', type: 'grup', data: { bina: 'A' } }, { id: 'A-AS1', type: 'cihaz', parentId: 'grup:A' },
  { id: 'A-AS2', type: 'cihaz', parentId: 'grup:A' },
  { id: 'grup:B', type: 'grup', data: { bina: 'B' } }, { id: 'grup:C', type: 'grup', data: { bina: 'C' } },
  { id: 'grup:D', type: 'grup', data: { bina: 'D' } },
]
const EDGES = [
  { id: 'e1', source: 'DS', target: 'A-AS1', data: { kodlar: ['L1'] } },
  { id: 'e2', source: 'grup:C', target: 'grup:D', data: { kodlar: ['L9'] } },
  { id: 'e3', source: 'grup:D', target: 'A-AS1', data: { kodlar: ['L5'] } },
  { id: 'e4', source: 'grup:D', target: 'grup:D', data: { kodlar: ['L7'] } },
]
const TEMSIL = { DS: 'DS', 'A-AS1': 'A-AS1', 'A-AS2': 'A-AS2', 'B-AS1': 'grup:B', 'B-AP1': 'grup:B' }
const SONUC = {
  bina_durumu: { A: 'kismi', B: 'cevrimdisi', C: 'ayakta', D: 'ayakta' }, cevrimdisi_binalar: ['B'], kismi_binalar: ['A'],
  yedege_gecen_binalar: ['C'], devreye_giren_yedekler: ['L9'], kopan_cihazlar: ['A-AS2', 'B-AP1', 'B-AS1'],
}

it('simülasyon kapalıyken (ya da sonuç yokken) sınıf yok', () => {
  expect(simulasyonAktif(BOS_SIMULASYON)).toBe(false)
  expect(simulasyonGorunumu(BOS_SIMULASYON, SONUC, NODES, EDGES, TEMSIL)).toBeNull()
  expect(simulasyonGorunumu({ arizali: ['DS'], kopan: [] }, undefined, NODES, EDGES, TEMSIL)).toBeNull()
})

it('düğüm ve kenar sınıfları yalnız /senaryo yanıtından ve seçilen arızalardan', () => {
  const g = simulasyonGorunumu({ arizali: ['DS'], kopan: ['L5'] }, SONUC, NODES, EDGES, TEMSIL)
  expect(Object.fromEntries(g.dugum)).toEqual({
    DS: 'sim-arizali', 'grup:A': 'sim-kismi', 'A-AS1': 'sim-etkisiz', 'A-AS2': 'sim-kopuk',
    'grup:B': 'sim-kopuk', 'grup:C': 'sim-yedekte', 'grup:D': 'sim-etkisiz',
  })
  expect(Object.fromEntries(g.kenar)).toEqual({ e1: 'sim-kopuk', e2: 'sim-yedek', e3: 'sim-arizali', e4: 'sim-etkisiz' })
})

it('kapalı grupta arızalı cihaz: bina durumu + sim-arizali-icerir', () => {
  const g = simulasyonGorunumu({ arizali: ['B-AS1'], kopan: [] }, SONUC, NODES, [], TEMSIL)
  expect(g.dugum.get('grup:B')).toBe('sim-kopuk sim-arizali-icerir')
})

it('kenar renkleri tasarım dilinin durum renkleri', () => {
  const temel = { stroke: '#38BDF8', strokeWidth: 2, opacity: 0.85 }
  expect(simKenarStili(temel, 'sim-arizali')).toMatchObject({ stroke: DURUM_RENK.cevrimdisi, strokeWidth: 3.5, opacity: 1 })
  expect(simKenarStili(temel, 'sim-yedek')).toMatchObject({ stroke: DURUM_RENK.ayakta, strokeWidth: 4.5 })
  expect(simKenarStili(temel, 'sim-etkisiz').opacity).toBe(0.12)
  expect(simKenarStili(temel, '')).toBe(temel)
})

it('şerit özeti: sıfır olanlar yazılmaz', () => {
  expect(simulasyonOzeti(SONUC)).toBe('1 bina koptu · 1 bina kısmi etkilendi · 1 bina yedeğe geçti · 3 cihaz erişilemiyor')
  expect(simulasyonOzeti({ cevrimdisi_binalar: [], kopan_cihazlar: [] })).toBe('etkisi yok (yedekli yollar taşıyor)')
  expect(simulasyonOzeti(undefined)).toBe('hesaplanıyor…')
})

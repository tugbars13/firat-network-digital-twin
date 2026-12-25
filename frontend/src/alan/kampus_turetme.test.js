import { describe, expect, it } from 'vitest'
import { binalar, cihazlar, baglantilar } from '../test/firat_verisi.js'
import {
  OMURGA_RENK, binalarinMerkezi, dagitimBinalari, hazirSenaryolar, kameraKumeleri, omurgaHatlari, omurgaRenkleri,
  veriMerkeziBinasi,
} from './kampus_turetme.js'

// P1'den önce arayüzde elle yazılı olan Fırat sabitleri (tarihçe için burada; kodda artık yok).
// Veriden türetilen değerler bunlarla AYNI olmalı: davranış değişmedi.
const ESKI_OMURGA = { BIDB: '#4A3FBF', MUH: '#1F7A6B', TEK: '#1F7A6B', REK: '#1F7A6B' }
const ESKI_KAMERA = {
  REK: ['BIDB', 'REK', 'TIP', 'FEN', 'ITB', 'VET'],
  MERKEZ: ['TEK', 'EGT', 'KUT', 'YEM', 'SAG', 'SPB', 'SUR', 'IIBF'],
  MUH: ['MUH', 'ILH', 'ECZ', 'MIM', 'AKM', 'MUZ'],
}

describe('Fırat: veriden türetilen = eski sabitler', () => {
  it('veri merkezi ve omurga renkleri', () => {
    expect(veriMerkeziBinasi(binalar)).toBe('BIDB')
    expect(omurgaRenkleri(binalar, cihazlar)).toEqual(ESKI_OMURGA)
    expect(dagitimBinalari(cihazlar)).toEqual(['MUH', 'TEK', 'REK'])
  })

  it('3B kamera kümeleri: aynı üç küme, doğudan batıya, açılış veri merkezinin kümesi', () => {
    const { kumeler, acilis } = kameraKumeleri(binalar)
    expect(kumeler.map((k) => [...k.kodlar].sort())).toEqual(
      [ESKI_KAMERA.REK, ESKI_KAMERA.MERKEZ, ESKI_KAMERA.MUH].map((l) => [...l].sort()))
    expect(kumeler.map((k) => k.etiket)).toEqual(['Doğu', 'Orta', 'Batı'])
    expect(acilis).toBe('Doğu')
  })

  it('hazır senaryolar: eski iki dağıtım + iki çekirdek senaryosu var, üçüncü dağıtım da eklendi', () => {
    const s = hazirSenaryolar(cihazlar)
    expect(s.map((x) => x.cihaz)).toEqual([['MUH-DS01'], ['TEK-DS01'], ['REK-DS01'], ['BIDB-CS01', 'BIDB-CS02']])
    expect(s[1].ad).toBe("Orta bölge dağıtım switch'i (TEK-DS01) arızası")    // eski metinle aynı
    expect(s[3].ad).toBe('İki çekirdek switch birden arızalı')
  })

  it('omurga hatları: harita ve 3B binalar arası 30 hattı çizer (24 bina hattı + 6 dağıtım–çekirdek)', () => {
    // Backend'in varsayılan omurga listesi 38'dir; farkı (çekirdek arası, sunucu hatları) bina içindedir
    const hatlar = omurgaHatlari(binalar, cihazlar, baglantilar)
    expect(hatlar.every((l) => l.a !== l.b)).toBe(true)
    expect(hatlar).toHaveLength(30)
    expect(new Set(hatlar.map((l) => l.tur))).toEqual(new Set(['BUILDING_UPLINK', 'DIST_CORE']))
  })
})

describe('genel kampüs (Fırat dışı)', () => {
  const b = [
    { kod: 'A', tur: 'Fakülte', bolge: 'Kuzey', enlem: 1, boylam: 1 },
    { kod: 'VM', tur: 'Veri merkezi', bolge: 'Merkez', enlem: 0, boylam: 2.1 },
    { kod: 'C', tur: 'Fakülte', bolge: 'Güney', enlem: 0, boylam: 2 },
  ]
  it('tek binalık veri merkezi bölgesi en yakın binanın kümesine katılır', () => {
    const { kumeler, acilis } = kameraKumeleri(b)
    expect(kumeler).toEqual([
      { anahtar: 'Güney', etiket: 'Güney', kodlar: ['VM', 'C'] },
      { anahtar: 'Kuzey', etiket: 'Kuzey', kodlar: ['A'] },
    ])
    expect(acilis).toBe('Güney')
  })
  it('veri merkezi yoksa: renk yok, açılış ilk küme; boş kampüs çökmez', () => {
    expect(veriMerkeziBinasi([b[0]])).toBeNull()
    expect(omurgaRenkleri([b[0]], [])).toEqual({})
    expect(kameraKumeleri([])).toEqual({ kumeler: [], acilis: null })
    expect(binalarinMerkezi([])).toEqual([0, 0])
    expect(hazirSenaryolar([])).toEqual([])
  })
  it('hiçbir binada bölge yoksa küme yok (yalnız "Tüm kampüs"); bölgesi olan tek bina varsa kümeler kurulur', () => {
    const bolgesiz = b.map(({ bolge, ...x }) => ({ ...x, bolge: '' }))
    expect(kameraKumeleri(bolgesiz)).toEqual({ kumeler: [], acilis: null })
    expect(kameraKumeleri(bolgesiz.map(({ bolge, ...x }) => x))).toEqual({ kumeler: [], acilis: null })
    expect(kameraKumeleri([{ ...bolgesiz[0], bolge: 'Kuzey' }, bolgesiz[2]]).kumeler.map((k) => k.anahtar))
      .toEqual(['Diğer', 'Kuzey'])
    expect(kameraKumeleri([{ ...bolgesiz[0], bolge: 'Kuzey' }, { ...bolgesiz[2], ag_kapsaminda: false }]).kumeler)
      .toEqual([{ anahtar: 'Kuzey', etiket: 'Kuzey', kodlar: ['A'] }])
  })
  it('renk sabitleri değişmedi', () => {
    expect(OMURGA_RENK).toEqual({ veriMerkezi: '#4A3FBF', dagitim: '#1F7A6B' })
  })
})

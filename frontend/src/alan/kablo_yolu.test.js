import { describe, expect, it } from 'vitest'
import { KEMER, KEMER_NOTU, KILIF_ACIKLAMASI, KILIF_NOTU, KILIF_RENGI, KOPUK_RENGI, NOTR_RENK, NOTR_RENK_GUNDUZ, PARLAK_RENGI, hatKalinligi, hatOpakligi, hatRengi, kabloCinsi } from './kablo_renkleri.js'
import { YEDEK_KAYMA_M, binaIciSema, birikimliUzunluk, cizgiler, hatDurumu, hatYolu, ortakKanallar, rogarlar, sikla, yanaKaydir, yolNoktasi } from './kablo_yolu.js'
import { kemerNoktalari, kemerler, seritVerisi } from './kemer.js'
import { enlemBoylamMetre, metreEnlemBoylam } from './geo.js'

const hat = (kod, ek = {}) => ({ kod, a: 'A', b: 'B', kaynak: `${kod}-K`, hedef: `${kod}-H`, yedek: false, hiz_gbps: 10, ...ek })

describe('kablo renkleri (tek kaynak)', () => {
  it('cins kablo türü adından; her cinsin rengi var, birbirinden farklı', () => {
    expect(kabloCinsi('Tek modlu fiber OS2 40G (binalar arası)')).toBe('tek-modlu')
    expect(kabloCinsi('Çok modlu fiber OM4 10G (bina içi)')).toBe('cok-modlu')
    expect(kabloCinsi('Bakır Cat6A PoE 1G')).toBe('bakir')
    expect(kabloCinsi(undefined)).toBe('bilinmiyor')
    expect(new Set(Object.values(KILIF_RENGI)).size).toBe(4)
    KILIF_ACIKLAMASI.forEach((k) => expect(KILIF_RENGI[k.cins]).toBeTruthy())
    expect(KILIF_NOTU).toBe('Renkler TIA-598 kılıf renk koduna göre; bakır rengi tasarım varsayımı.')
  })
})

describe('görünüm kuralları (ADR-042)', () => {
  const os2 = hat('1', { kablo_turu: 'Tek modlu fiber OS2 10G (binalar arası)' })
  it('renk: varsayılan nötr, seçilince tür rengi, kopuk kırmızı, trafiği taşıyan yedek parlak', () => {
    expect(['normal', 'sonuk', 'secili', 'kopuk', 'parlak'].map((d) => hatRengi(os2, d)))
      .toEqual([NOTR_RENK, NOTR_RENK, KILIF_RENGI['tek-modlu'], KOPUK_RENGI, PARLAK_RENGI])
    expect(hatRengi(os2, 'normal', true)).toBe(NOTR_RENK_GUNDUZ)
  })
  it('kalınlık = kapasite; yedek birincilden soluk ama trafik taşırken değil', () => {
    expect(hatKalinligi(40)).toBeGreaterThan(hatKalinligi(10))
    const yedek = { ...os2, yedek: true }
    expect(hatOpakligi(yedek, 'normal')).toBeLessThan(hatOpakligi(os2, 'normal'))
    expect(hatOpakligi(yedek, 'parlak')).toBe(1)
    expect(KEMER_NOTU).toBe('Kemer = mantıksal bağlantı, fiziksel güzergah seçince gösterilir; kalınlık = kapasite; renk = kablo türü (TIA-598).')
  })
})

describe('kemer', () => {
  it('çatıdan çatıya; tepe yüksekliği mesafeyle orantılı', () => {
    const tepe = (d) => kemerNoktalari([0, 10, 0], [d, 10, 0], 0, 2)
    expect(tepe(100)[0]).toEqual([0, 10, 0]); expect(tepe(100)[2]).toEqual([100, 10, 0])
    expect(tepe(100)[1][1] - 10).toBeCloseTo(100 * KEMER.yukselme)
    expect(tepe(200)[1][1] - 10).toBeCloseTo(200 * KEMER.yukselme)
  })
  it('aynı iki bina arasındaki ikinci hat yana açılır (yazılış yönünden bağımsız); çatısı bilinmeyen çizilmez', () => {
    const c = { A: [0, 0, 0], B: [100, 0, 0] }
    const k = kemerler([{ hat: hat('1'), durum: 'normal' }, { hat: hat('2', { yedek: true }), durum: 'normal' }, { hat: hat('3', { a: 'YOK' }), durum: 'normal' }], c)
    expect(k.map((x) => x.hat.kod)).toEqual(['1', '2'])
    expect(k[0].noktalar[24][2]).toBeCloseTo(0)
    expect(Math.abs(k[1].noktalar[24][2])).toBeCloseTo(100 * KEMER.yanaAcilma)
    expect(kemerNoktalari([100, 0, 0], [0, 0, 0], 1)[24][2]).toBeCloseTo(k[1].noktalar[24][2])
  })
  it('şerit: her nokta iki köşe, uzaklık yol boyunca artar', () => {
    const v = seritVerisi([[0, 0, 0], [10, 0, 0], [10, 5, 0]])
    expect([...v.uzaklik]).toEqual([0, 0, 10, 10, 15, 15]); expect(v.boy).toBe(15)
    expect(v.sira).toHaveLength(12); expect([...v.kenar]).toEqual([-1, 1, -1, 1, -1, 1])
  })
})

describe('ortakKanallar', () => {
  const g = (...n) => n.map((x) => [39.2 + x[0] / 1e4, 38.6 + x[1] / 1e4])
  const h = (kod, yedek, nokta, ek) => ({ hat: hat(kod, { tur: 'BUILDING_UPLINK', yedek, guzergah: g(...nokta), ...ek }), yol: nokta })
  const p = h('p', false, [[0, 0], [0, 10], [10, 10], [20, 10], [20, 0]])
  it('birincil ve yedeğin ortak bölümü; binadan yola iniş sayılmaz', () => {
    const [o] = ortakKanallar([p, h('y', true, [[0, 0], [0, 10], [10, 10], [10, 30], [0, 30]])])
    expect(o.anahtar).toBe('A')
    expect(o.parcalar).toEqual([[[0, 10], [10, 10]]])
    expect(o.metre).toBe(87)                       // 0,001° boylam, 38,6° enlemde ≈ 86,9 m
  })
  it('yedek yoksa, güzergâh yoksa ya da farklı yoldaysa boş; dağıtım switch\'leri ayrı grup', () => {
    expect(ortakKanallar([p])).toEqual([])
    expect(ortakKanallar([p, { hat: hat('y', { tur: 'BUILDING_UPLINK', yedek: true }), yol: [[0, 0], [1, 1]] }])).toEqual([])
    expect(ortakKanallar([p, h('y', true, [[0, 0], [0, -10], [20, -10], [20, 0]])])).toEqual([])
    const ds = (kod, yedek, kaynak) => h(kod, yedek, p.yol, { tur: 'DIST_CORE', kaynak })
    expect(ortakKanallar([ds('1', false, 'X'), ds('2', true, 'Y')])).toEqual([])
    expect(ortakKanallar([ds('1', false, 'X'), ds('2', true, 'X')]).map((o) => o.anahtar)).toEqual(['X'])
  })
})

describe('hatYolu', () => {
  const metre = ([boylam, enlem]) => [boylam * 10, enlem * 10]
  const yer = { A: [1, 2], B: [3, 4] }
  it('güzergâh varsa onu, yoksa iki bina arası düz çizgiyi verir; ucu bilinmeyen hat çizilmez', () => {
    expect(hatYolu(hat('1', { guzergah: [[2, 1], [2, 3], [4, 3]] }), yer, metre)).toEqual([[20, 10], [20, 30], [40, 30]])
    expect(hatYolu(hat('1', { guzergah: null }), yer, metre)).toEqual([[20, 10], [40, 30]])
    expect(hatYolu(hat('1', { b: 'YOK' }), yer, metre)).toBeNull()
  })
})

describe('hatDurumu', () => {
  it('normalde hepsi normal; bina seçilince onun hatları seçili, diğerleri sönük', () => {
    expect(hatDurumu(hat('1'), {})).toBe('normal')
    expect(hatDurumu(hat('1'), { secili: 'A' })).toBe('secili')
    expect(hatDurumu(hat('1'), { secili: 'C' })).toBe('sonuk')
    expect(hatDurumu(hat('1'), { seciliHat: '1' })).toBe('secili')
  })
  it('simülasyon: koparılan ya da ucu arızalı/kopuk hat kırmızı, devreye giren yedek parlak, etkilenmeyen sönük', () => {
    const s = { simAktif: true }
    expect(hatDurumu(hat('1'), { ...s, kopan: ['1'] })).toBe('kopuk')
    expect(hatDurumu(hat('1'), { ...s, arizali: ['1-H'] })).toBe('kopuk')
    expect(hatDurumu(hat('1'), { ...s, kopanCihazlar: ['1-K'] })).toBe('kopuk')
    expect(hatDurumu(hat('1'), { ...s, yedekHatlar: ['1'] })).toBe('parlak')
    expect(hatDurumu(hat('1'), { ...s, kopan: ['1'], yedekHatlar: ['1'] })).toBe('kopuk')
    expect(hatDurumu(hat('1'), s)).toBe('sonuk')
    expect(hatDurumu(hat('1'), { ...s, secili: 'A' })).toBe('secili')
  })
})

describe('cizgiler', () => {
  const ortak = [[0, 0], [100, 0]]
  it('ortak yol parçası bir kez, kalın hatla çizilir; ayrılan parça kendi hattıyla', () => {
    const c = cizgiler([
      { hat: hat('ince'), yol: [...ortak, [100, 50]], durum: 'normal' },
      { hat: hat('kalin', { hiz_gbps: 40 }), yol: [...ortak, [200, 0]], durum: 'normal' },
    ])
    expect(c.map((x) => [x.hat.kod, x.yol])).toEqual([
      ['kalin', [[0, 0], [100, 0], [200, 0]]], ['ince', [[100, 0], [100, 50]]]])
  })
  it('yedek birincilin yanına kayar; ters yönde yazılmış yedekler aynı tarafa', () => {
    const c = cizgiler([
      { hat: hat('b'), yol: ortak, durum: 'normal' },
      { hat: hat('y1', { yedek: true }), yol: ortak, durum: 'normal' },
      { hat: hat('y2', { yedek: true }), yol: [[300, 0], [200, 0]], durum: 'normal' },
    ])
    const y = Object.fromEntries(c.map((x) => [x.hat.kod, x.yol.map((p) => p[1])]))
    expect(y).toEqual({ b: [0, 0], y1: [YEDEK_KAYMA_M, YEDEK_KAYMA_M], y2: [YEDEK_KAYMA_M, YEDEK_KAYMA_M] })
  })
  it('farklı durumdaki hat ortak yolda da kendi rengiyle çizilir; parlak en üstte', () => {
    const c = cizgiler([
      { hat: hat('p'), yol: ortak, durum: 'parlak' }, { hat: hat('s'), yol: ortak, durum: 'sonuk' }, { hat: hat('k'), yol: ortak, durum: 'kopuk' }])
    expect(c.map((x) => x.hat.kod)).toEqual(['s', 'k', 'p'])
  })
  it('köşede kayma sınırlıdır (sivri köşe uzağa fırlamaz)', () => {
    const k = yanaKaydir([[0, 0], [100, 0], [0, 1]], 6)
    k.forEach((p, i) => expect(Math.hypot(p[0] - [0, 100, 0][i], p[1] - [0, 0, 1][i])).toBeLessThanOrEqual(12.01))
  })
})

describe('rogarlar', () => {
  it('yalnız yolların ayrıldığı kavşakta; bina ucu ve düz geçiş sayılmaz', () => {
    const y1 = [[0, 0], [50, 0], [100, 0]], y2 = [[0, 0], [50, 0], [50, 80]]
    expect(rogarlar([y1, y2])).toEqual([[50, 0]])
    expect(rogarlar([y1, y1])).toEqual([])
    expect(rogarlar([[[0, 0], [9, 0]], [[0, 0], [0, 9]], [[0, 0], [-9, 0]]])).toEqual([])
  })
})

it('sikla: uzun parça bölünür, uçlar ve şekil aynı', () => {
  expect(sikla([[0, 0], [90, 0], [90, 10]], 30)).toEqual([[0, 0], [30, 0], [60, 0], [90, 0], [90, 10]])
})

it('yolNoktasi: yol boyunca metre; sonu aşmaz', () => {
  const yol = [[0, 0], [10, 0], [10, 10]], kum = birikimliUzunluk(yol)
  expect(kum).toEqual([0, 10, 20])
  expect(yolNoktasi(yol, kum, 15)).toEqual([10, 5])
  expect(yolNoktasi(yol, kum, 99)).toEqual([10, 10])
})

it('binaIciSema: yalnız o binanın içi; AP kendi switch\'ine bağlı, binalar arası hat yok', () => {
  const cihazlar = [{ kod: 'S1', bina: 'A', tur: 'Erişim switch', kat: 1 }, { kod: 'S2', bina: 'A', tur: 'Erişim switch', kat: 2 },
    { kod: 'P1', bina: 'A', tur: 'AP', kat: 1 }, { kod: 'X', bina: 'B', tur: 'Erişim switch', kat: 1 }]
  const s = binaIciSema('A', cihazlar, [
    { kod: 'L1', kaynak: 'S1', hedef: 'S2', kablo_turu: 'Çok modlu fiber OM4' }, { kod: 'L2', kaynak: 'P1', hedef: 'S1', kablo_turu: 'Bakır' },
    { kod: 'L3', kaynak: 'S1', hedef: 'X', kablo_turu: 'Tek modlu fiber' }], [100, 100], 14)
  expect(s.kablolar.map((k) => k.kod)).toEqual(['L1', 'L2'])
  expect(s.dugumler.map((d) => d.kod).sort()).toEqual(['P1', 'S1', 'S2'])
  s.dugumler.forEach((d) => expect(Math.hypot(d.x - 100, d.y - 100)).toBeLessThanOrEqual(14.001))
})

it('metreEnlemBoylam, enlemBoylamMetre\'nin tersi', () => {
  const m = { enlem: 38.68, boylam: 39.2 }
  const [enlem, boylam] = metreEnlemBoylam(enlemBoylamMetre(38.69, 39.21, m), m)
  expect(enlem).toBeCloseTo(38.69, 9); expect(boylam).toBeCloseTo(39.21, 9)
})

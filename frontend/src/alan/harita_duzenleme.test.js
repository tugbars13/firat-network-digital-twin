import { describe, expect, it } from 'vitest'
import { binaBosMu, binaDegisenAlanlar, binaGovdesi, binaSilmeOnayi, konum, sekilsizBinalar, tasimaGovdesi, ZEMIN_ANAHTARI, zeminTercihiOku, zeminTercihiYaz }
  from './harita_duzenleme.js'

const YER = { enlem: 38.676, boylam: 39.201 }

describe('bina ekleme gövdesi', () => {
  it('sayılar sayıya, kod büyük harfe; konum tıklanan noktadan', () => {
    expect(binaGovdesi({ kod: ' spr ', ad: 'Spor salonu', tur: 'Spor tesisi', kat: '2', kullanici: '150' }, YER))
      .toEqual({ kod: 'SPR', ad: 'Spor salonu', tur: 'Spor tesisi', kat: 2, kullanici: 150, ...YER })
  })
  it('boş alan gönderilmez: zorunluysa backend 422 ile alanın altına yazar (doğrulama tek yerde)', () => {
    expect(binaGovdesi({ kod: 'SPR', ad: '', tur: '', kat: '', kullanici: '' }, YER)).toEqual({ kod: 'SPR', ...YER })
  })
  it('kullanıcı 0 geçerli bir değerdir (boş değil)', () => {
    expect(binaGovdesi({ kullanici: '0' }, YER).kullanici).toBe(0)
  })
  it('Leaflet noktası 6 ondalığa yuvarlanır', () => {
    expect(konum({ lat: 38.67612345678, lng: 39.20198765432 })).toEqual({ enlem: 38.676123, boylam: 39.201988 })
  })
})

describe('taşıma gövdesi', () => {
  const bina = { kod: 'SPR', ...YER }
  it('yalnız konum değiştiyse PATCH gövdesi', () => {
    expect(tasimaGovdesi(bina, { enlem: 38.677, boylam: 39.201 })).toEqual({ enlem: 38.677, boylam: 39.201 })
  })
  it('yerinden oynamadıysa istek yok', () => {
    expect(tasimaGovdesi(bina, { ...YER })).toBeNull()
    expect(tasimaGovdesi(bina, null)).toBeNull()
  })
})

describe('şekilsiz binalar', () => {
  const binalar = [{ kod: 'MUH' }, { kod: 'SPR' }]
  it('şekil listesinde olmayanlar', () => {
    expect([...sekilsizBinalar(binalar, { features: [{ properties: { kod: 'MUH' } }] })]).toEqual(['SPR'])
  })
  it('şekil listesi yoksa (404 → null) hepsi şekilsiz', () => {
    expect([...sekilsizBinalar(binalar, null)]).toEqual(['MUH', 'SPR'])
  })
})

describe('OSM zemin tercihi (tarayıcıda hatırlanır)', () => {
  const sahteDepo = () => {
    const m = new Map()
    return { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v) }
  }
  it('yazılan tercih okunur; hiç yazılmadıysa kapalı', () => {
    const d = sahteDepo()
    expect(zeminTercihiOku(d)).toBe(false)
    zeminTercihiYaz(d, true)
    expect(d.getItem(ZEMIN_ANAHTARI)).toBe('1')
    expect(zeminTercihiOku(d)).toBe(true)
    zeminTercihiYaz(d, false)
    expect(zeminTercihiOku(d)).toBe(false)
  })
  it('depolama kapalıysa (gizli pencere) hata fırlamaz, varsayılan kapalı', () => {
    const kapali = { getItem: () => { throw new Error('SecurityError') }, setItem: () => { throw new Error('QuotaExceeded') } }
    expect(zeminTercihiOku(kapali)).toBe(false)
    expect(() => zeminTercihiYaz(kapali, true)).not.toThrow()
    expect(zeminTercihiOku(undefined)).toBe(false)
  })
})

describe('bina düzenleme: yalnız değişen alanlar', () => {
  const eski = { kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: 2, kullanici: 150 }
  const form = { kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: '2', kullanici: '150' }
  it('hiçbir şey değişmediyse boş (istek atılmaz); sayı metni aynı sayıysa değişmemiş sayılır', () => {
    expect(binaDegisenAlanlar(eski, form)).toEqual({})
    expect(binaDegisenAlanlar(eski, { ...form, ad: ' Spor ' })).toEqual({})
  })
  it('değişenler gider, sayılar sayı; kod hiç gönderilmez', () => {
    expect(binaDegisenAlanlar(eski, { ...form, kod: 'XYZ', ad: 'Spor salonu', kat: '3' }))
      .toEqual({ ad: 'Spor salonu', kat: 3 })
    expect(binaDegisenAlanlar(eski, { ...form, tur: 'Diğer', kullanici: '0' })).toEqual({ tur: 'Diğer', kullanici: 0 })
  })
  it('boşaltılan alan "" olarak gider: boş olamayacağını backend söyler (422)', () => {
    expect(binaDegisenAlanlar(eski, { ...form, ad: '', kat: '' })).toEqual({ ad: '', kat: '' })
  })
})

describe('bina silme onayı', () => {
  it('istemcinin listesine göre boş mu', () => {
    const cihazlar = [{ kod: 'MUH-AS01', bina: 'MUH' }]
    expect(binaBosMu(cihazlar, 'SPR')).toBe(true)
    expect(binaBosMu(cihazlar, 'MUH')).toBe(false)
  })
  it('boş bina için kısa onay metni ve "Sil" düğmesi', () => {
    expect(binaSilmeOnayi('SPR')).toEqual({ baslik: 'Bina silinsin mi?',
      mesaj: 'SPR binası silinecek. Bu işlem geri alınamaz.', evetMetni: 'Sil' })
  })
})

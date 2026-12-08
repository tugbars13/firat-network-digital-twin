import { describe, expect, it } from 'vitest'
import { BOS_FILTRE, filtrele, filtreVarMi, gosterAdresi, grupla, kuralAdi, secenekler, uyariSatirlari } from './uyarilar.js'

const BINALAR = [{ kod: 'MUH' }, { kod: 'ECZ' }, { kod: 'BIDB' }]
const CIHAZLAR = [{ kod: 'MUH-DS01', bina: 'MUH' }, { kod: 'ECZ-AS01', bina: 'ECZ' }, { kod: 'BIDB-CS01', bina: 'BIDB' }]
const HATLAR = [{ kod: 'L0047', kaynak: 'MUH-AS01', hedef: 'MUH-DS01' }, { kod: 'L0100', kaynak: 'ECZ-AS01', hedef: 'MUH-DS01' }]
const ADLAR = { SPOF: 'Tek hata noktası (SPOF)', '20:1-asimi': 'Aşırı abonelik 20:1 aşımı', 'T8-ip-cakisma': 'Yönetim IP çakışması' }
const u = (kural, oge, seviye = 'UYARI') => ({ kural, kural_adi: ADLAR[kural], oge, seviye, mesaj: `${oge}: …`, ipucu: `${kural} ipucu` })
const UYARILAR = [
  u('T8-ip-cakisma', 'BIDB-CS01', 'CAKISMA'),
  u('SPOF', 'MUH-DS01'), u('SPOF', 'L0100'), u('SPOF', 'ECZ-AS01'),
  u('20:1-asimi', 'MUH'), u('20:1-asimi', 'ECZ'),
  u('yeni-kural', 'BILINMEYEN'),
]
const SATIRLAR = uyariSatirlari(UYARILAR, BINALAR, CIHAZLAR, HATLAR)

describe('uyarı satırları', () => {
  it('öğenin türü ve binası listelerden bulunur; bağlantının binası kaynak cihazınınkidir', () => {
    expect(SATIRLAR.map((s) => [s.oge, s.tur, s.bina])).toEqual([
      ['BIDB-CS01', 'cihaz', 'BIDB'], ['MUH-DS01', 'cihaz', 'MUH'], ['L0100', 'baglanti', 'ECZ'],
      ['ECZ-AS01', 'cihaz', 'ECZ'], ['MUH', 'bina', 'MUH'], ['ECZ', 'bina', 'ECZ'], ['BILINMEYEN', null, null],
    ])
  })

  it('backend alanları (mesaj, ipucu, seviye) olduğu gibi kalır; anahtarlar benzersiz', () => {
    expect(SATIRLAR[1]).toMatchObject({ mesaj: 'MUH-DS01: …', ipucu: 'SPOF ipucu', seviye: 'UYARI' })
    expect(new Set(SATIRLAR.map((s) => s.anahtar)).size).toBe(SATIRLAR.length)
  })
})

describe('gruplama ve seçenekler', () => {
  it('kurala göre gruplar, backend sırasıyla (en ciddi üstte); grup başlığında sayı', () => {
    expect(grupla(SATIRLAR).map((g) => [g.kural, g.uyarilar.length, g.seviye]))
      .toEqual([['T8-ip-cakisma', 1, 'CAKISMA'], ['SPOF', 3, 'UYARI'], ['20:1-asimi', 2, 'UYARI'], ['yeni-kural', 1, 'UYARI']])
  })

  it('grup adı backend\'in kural_adi alanından; ad yoksa kural kodu', () => {
    expect(grupla(SATIRLAR).map((g) => g.ad))
      .toEqual(['Yönetim IP çakışması', 'Tek hata noktası (SPOF)', 'Aşırı abonelik 20:1 aşımı', 'yeni-kural'])
    expect(kuralAdi({ kural: 'x', kural_adi: '' })).toBe('x')
  })

  it('filtre seçenekleri: kurallar sayılarıyla, binalar alfabetik, yalnız geçen seviyeler', () => {
    const s = secenekler(SATIRLAR)
    expect(s.kurallar.map((k) => `${k.kod}:${k.sayi}`)).toEqual(['T8-ip-cakisma:1', 'SPOF:3', '20:1-asimi:2', 'yeni-kural:1'])
    expect(s.binalar).toEqual(['BIDB', 'ECZ', 'MUH'])
    expect(s.seviyeler.map((x) => x.kod)).toEqual(['CAKISMA', 'UYARI'])
  })
})

describe('filtre', () => {
  it('boş filtre hepsini gösterir', () => {
    expect(filtrele(SATIRLAR, BOS_FILTRE)).toHaveLength(7)
    expect(filtreVarMi(BOS_FILTRE)).toBe(false)
  })

  it('kural, bina ve seviye birlikte daraltır', () => {
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, kural: 'SPOF' }).map((s) => s.oge)).toEqual(['MUH-DS01', 'L0100', 'ECZ-AS01'])
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, kural: 'SPOF', bina: 'ECZ' }).map((s) => s.oge)).toEqual(['L0100', 'ECZ-AS01'])
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, seviye: 'CAKISMA' }).map((s) => s.oge)).toEqual(['BIDB-CS01'])
  })

  it('kod araması büyük/küçük harf duyarsız; öğe kodunda ve binada arar', () => {
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, arama: ' muh-ds ' }).map((s) => s.oge)).toEqual(['MUH-DS01'])
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, arama: 'ecz' }).map((s) => s.oge)).toEqual(['L0100', 'ECZ-AS01', 'ECZ'])
    expect(filtrele(SATIRLAR, { ...BOS_FILTRE, arama: 'yok' })).toEqual([])
  })
})

describe('Göster adresi', () => {
  it('cihaz ve kablo → Mantıksal, bina → Harita; seçim adreste', () => {
    expect(gosterAdresi('firat', SATIRLAR[1])).toBe('/firat/mantiksal?secili=MUH-DS01')
    expect(gosterAdresi('firat', SATIRLAR[2])).toBe('/firat/mantiksal?secili=L0100')
    expect(gosterAdresi('firat', SATIRLAR[4])).toBe('/firat/harita?secili=MUH')
  })

  it('türü bilinmeyen öğede adres yok', () => {
    expect(gosterAdresi('firat', SATIRLAR[6])).toBeNull()
  })
})

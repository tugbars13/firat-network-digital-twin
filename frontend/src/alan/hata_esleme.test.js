import { describe, expect, it } from 'vitest'
import { ApiHatasi } from '../api/istemci.js'
import { alanMesaji, kuralAlanlari, hataGosterimi } from './hata_esleme.js'

describe('hataGosterimi', () => {
  it('409 + silinecekler listesi → onay penceresi', () => {
    const h = new ApiHatasi(409, "'MUH' binasında 2 cihaz ...", { ayrinti: { cihazlar: ['MUH-AS01', 'MUH-AP001'], baglantilar: ['L0047'] } })
    const g = hataGosterimi(h)
    expect(g.tur).toBe('onay')
    expect(g.ozet).toBe('2 cihaz ve 1 bağlantı')
    expect(g.gruplar.map((x) => x.alan)).toEqual(['cihazlar', 'baglantilar'])
  })
  it('409 listesiz (kod var, dolu port) → bildirim, kural mesajlarıyla', () => {
    const h = new ApiHatasi(409, 'Kod var', { hatalar: [{ kural: 'port-dolu', seviye: 'CAKISMA', mesaj: 'MUH-AP001 dolu' }] })
    expect(hataGosterimi(h)).toMatchObject({ tur: 'bildirim', seviye: 'hata', ayrintilar: ['MUH-AP001 dolu'] })
  })
  it('422 pydantic türleri Türkçe metne çevrilir (bina formu); bilinmeyen tür olduğu gibi', () => {
    const h = new ApiHatasi(422, 'x', { detail: [
      { loc: ['body', 'kullanici'], type: 'missing', msg: 'Field required' },
      { loc: ['body', 'kat'], type: 'greater_than_equal', ctx: { ge: 1 }, msg: 'Input should be greater than or equal to 1' },
      { loc: ['body', 'kod'], type: 'string_pattern_mismatch', msg: "String should match pattern '...'" },
    ] })
    expect(hataGosterimi(h).alanlar).toEqual({ kullanici: 'Zorunlu alan', kat: 'En az 1 olmalı', kod: 'Biçim uygun değil' })
    expect(alanMesaji({ type: 'baska', msg: 'aynen' })).toBe('aynen')
    // düzenlemede boşaltılan sayı/tür alanı "" gider: "sayı değil" yerine asıl anlam
    expect(alanMesaji({ type: 'int_parsing', input: '', msg: 'Input should be a valid integer' })).toBe('Boş bırakılamaz')
    expect(alanMesaji({ type: 'int_parsing', input: 'abc' })).toBe('Sayı olmalı')
  })
  it('422 pydantic → alan adına göre mesaj', () => {
    const h = new ApiHatasi(422, 'x', { detail: [{ loc: ['body', 'kat'], msg: 'en fazla 200' }] })
    expect(hataGosterimi(h).alanlar).toEqual({ kat: 'en fazla 200' })
  })
  it('503, 405 ve ağ hatası → kalıcı şerit', () => {
    expect(hataGosterimi(new ApiHatasi(503, 'Docker kapalı'))).toMatchObject({ tur: 'serit', kimlik: 'veritabani', mesaj: 'Docker kapalı' })
    expect(hataGosterimi(new ApiHatasi(405, 'salt okunur'))).toMatchObject({ tur: 'serit', kimlik: 'salt-okunur' })
    expect(hataGosterimi(new ApiHatasi(null, 'ulaşılamadı'))).toMatchObject({ tur: 'serit', kimlik: 'baglanti' })
  })
  it('404 → uyarı bildirimi', () => {
    expect(hataGosterimi(new ApiHatasi(404, 'Cihaz yok'))).toMatchObject({ tur: 'bildirim', seviye: 'uyari' })
  })
})

import { saglikSeridi, yazilabilirMi } from './hata_esleme.js'

describe('saglikSeridi', () => {
  it('her şey yolundaysa şerit yok', () => {
    expect(saglikSeridi({ durum: 'ok', depo: 'sql', veritabani: 'erişilebilir' }, null)).toBeNull()
  })
  it('CSV deposu → sarı salt okunur şeridi; veritabanı yok → kırmızı', () => {
    expect(saglikSeridi({ depo: 'csv' })).toMatchObject({ seviye: 'uyari', kimlik: 'salt-okunur' })
    expect(saglikSeridi({ depo: 'sql', veritabani: 'erişilemiyor' })).toMatchObject({ seviye: 'hata', kimlik: 'veritabani' })
  })
  it('backend kapalı → bağlantı şeridi', () => {
    expect(saglikSeridi(undefined, new ApiHatasi(null, 'yok'))).toMatchObject({ kimlik: 'baglanti' })
  })
})

describe('korunan kampüs (ADR-031): karar kampüs yanıtının salt_okunur alanından', () => {
  const SQL = { depo: 'sql', veritabani: 'erişilebilir' }
  const KORUNAN = { kod: 'ornek', salt_okunur: true, deneme_kampusu: 'ornek-deneme' }
  it('korunan kampüste mavi bilgi şeridi + deneme kampüsüne geçiş', () => {
    expect(saglikSeridi(SQL, null, KORUNAN)).toMatchObject(
      { seviye: 'bilgi', kimlik: 'korunan', baslik: 'Salt okunur örnek kampüs', mesaj: 'denemeler için', gecis: 'ornek-deneme' })
    expect(saglikSeridi(SQL, null, { ...KORUNAN, deneme_kampusu: null })).toMatchObject({ gecis: null })
    expect(saglikSeridi(SQL, null, { kod: 'x', salt_okunur: false })).toBeNull()
  })
  it('veritabanı sorunu korunan şeridinden önce gelir', () => {
    expect(saglikSeridi({ depo: 'sql', veritabani: 'erişilemiyor' }, null, KORUNAN)).toMatchObject({ kimlik: 'veritabani' })
  })
  it('yazma düğmeleri: SQL + erişilebilir + korunmayan kampüs', () => {
    expect(yazilabilirMi(SQL, { kod: 'x', salt_okunur: false })).toBe(true)
    expect(yazilabilirMi(SQL, KORUNAN)).toBe(false)
    expect(yazilabilirMi(SQL, null)).toBe(false)                       // kampüs bilgisi henüz yok
    expect(yazilabilirMi({ depo: 'csv' }, { kod: 'x', salt_okunur: false })).toBe(false)
  })
  it('403 → uyarı bildirimi (kimlik korunan: kampüs listesi tazelenir)', () => {
    expect(hataGosterimi(new ApiHatasi(403, 'Bu örnek kampüs salt okunur'))).toMatchObject(
      { tur: 'bildirim', seviye: 'uyari', kimlik: 'korunan', baslik: 'Salt okunur örnek kampüs' })
  })
})

describe('kural bulgularından alan hataları (katalog, P7b)', () => {
  const bulgu = (kural, alan, mesaj, seviye = 'GECERSIZ') => ({ kural, seviye, alan, oge: 'Yeni model', mesaj: `Yeni model: ${mesaj}`, ipucu: `${kural} ipucu` })
  it('422: alan taşıyan bulgu alanın altına (öğe adı önekisiz), ipucu ayrı; pydantic hatası aynı alanda önce gelir', () => {
    const h = new ApiHatasi(422, 'Model geçersiz', {
      hatalar: [bulgu('katalog-fiyat', 'birim_fiyat', 'birim fiyat 0 ya da pozitif olmalı (TL)'), bulgu('katalog-hiz', 'port_hizi_gbps', 'port hızı pozitif olmalı')],
    })
    const g = hataGosterimi(h)
    expect(g.alanlar).toEqual({ birim_fiyat: 'birim fiyat 0 ya da pozitif olmalı (TL)', port_hizi_gbps: 'port hızı pozitif olmalı' })
    expect(g.alanIpuclari).toEqual({ birim_fiyat: 'katalog-fiyat ipucu', port_hizi_gbps: 'katalog-hiz ipucu' })
    const tip = new ApiHatasi(422, 'x', { detail: [{ loc: ['body', 'port_sayisi'], type: 'int_parsing', msg: '...' }] })
    expect(hataGosterimi(tip).alanlar).toEqual({ port_sayisi: 'Sayı olmalı' })
  })
  it('409 (aynı ad): alan hatası da döner; alansız 409 eskisi gibi', () => {
    const g = hataGosterimi(new ApiHatasi(409, 'Çakışıyor', { hatalar: [bulgu('katalog-model-tekrari', 'model', 'katalogda bu adda bir model zaten var', 'CAKISMA')] }))
    expect(g).toMatchObject({ tur: 'bildirim', alanlar: { model: 'katalogda bu adda bir model zaten var' } })
    expect(hataGosterimi(new ApiHatasi(409, 'Kod var', { hatalar: [{ kural: 'x', mesaj: 'y' }] })).alanlar).toBeUndefined()
  })
  it('kuralAlanlari: alansız bulgu atlanır, aynı alanda ilki kalır', () => {
    expect(kuralAlanlari([{ mesaj: 'a' }, { alan: 'm', mesaj: 'b' }, { alan: 'm', mesaj: 'c' }]))
      .toEqual({ alanlar: { m: 'b' }, ipuclari: {} })
  })
})

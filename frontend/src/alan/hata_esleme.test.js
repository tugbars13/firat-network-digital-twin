import { describe, expect, it } from 'vitest'
import { ApiHatasi } from '../api/istemci.js'
import { hataGosterimi } from './hata_esleme.js'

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

import { saglikSeridi } from './hata_esleme.js'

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

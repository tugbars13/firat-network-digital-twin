import { describe, expect, it } from 'vitest'
import { BOS_MODEL_FORMU, hizMetni, katalogGruplari, metreMetni, portOzeti, tlMetni, yeniModelGovdesi } from './katalog.js'

const m = (model, tur, ek = {}) => ({ model, tur, port_sayisi: 48, port_hizi_gbps: 1, uplink_sayisi: 4, uplink_hizi_gbps: 10, ...ek })

describe('metinler', () => {
  it('hız, port özeti, TL ve metre', () => {
    expect([hizMetni(1), hizMetni(2.5), hizMetni(0.1), hizMetni(null)]).toEqual(['1G', '2,5G', '100M', '—'])
    expect(portOzeti(m('A', 'ACCESS'))).toBe('48 × 1G + 4 × 10G uplink')
    expect(portOzeti(m('P', 'AP', { port_sayisi: 0, uplink_sayisi: 1, uplink_hizi_gbps: 1 }))).toBe('1 × 1G uplink')
    expect(portOzeti(m('C', 'CORE', { uplink_sayisi: 0, uplink_hizi_gbps: null }))).toBe('48 × 1G')
    expect([tlMetni(60000), tlMetni(1500.5), tlMetni(null)]).toEqual(['60.000 TL', '1.500,5 TL', '—'])
    expect([metreMetni(10000), metreMetni(null)]).toEqual(['10.000 m', '—'])
  })
})

describe('türe göre gruplama', () => {
  it('katman sırasıyla (çekirdekten AP\'ye); grup içinde backend sırası; bilinmeyen tür sonda', () => {
    const g = katalogGruplari([m('E1', 'ACCESS'), m('AP1', 'AP'), m('X', 'YENI_TUR'), m('C1', 'CORE'), m('E2', 'ACCESS')])
    expect(g.map((x) => [x.tur, x.modeller.map((y) => y.model)])).toEqual([
      ['CORE', ['C1']], ['ACCESS', ['E1', 'E2']], ['AP', ['AP1']], ['YENI_TUR', ['X']],
    ])
    expect(katalogGruplari(undefined)).toEqual([])
  })
})

describe('form → istek gövdesi', () => {
  it('boş alanlar gönderilmez, sayılar çevrilir, virgül kabul edilir; denetim yok', () => {
    expect(yeniModelGovdesi({ ...BOS_MODEL_FORMU, model: 'Yeni', port_sayisi: '24', port_hizi_gbps: '2,5', birim_fiyat: '-5' }))
      .toEqual({ model: 'Yeni', tur: 'ACCESS', port_sayisi: 24, port_hizi_gbps: 2.5, birim_fiyat: -5 })
  })
  it('sayıya çevrilemeyen metin olduğu gibi gider (backend "Sayı olmalı" der)', () => {
    expect(yeniModelGovdesi({ ...BOS_MODEL_FORMU, port_sayisi: 'çok' }).port_sayisi).toBe('çok')
  })
})

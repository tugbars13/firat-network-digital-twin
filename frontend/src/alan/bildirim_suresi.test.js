import { describe, expect, it } from 'vitest'
import { bildirimSuresi } from './bildirim_suresi.js'

describe('bildirim süresi', () => {
  it('başarı 4 sn (sayaç farkı listesi olsa da)', () => {
    expect(bildirimSuresi({ seviye: 'basari' })).toBe(4000)
    expect(bildirimSuresi({ seviye: 'basari', ayrintilar: ['SPOF 25 → 26'] })).toBe(4000)
  })

  it('uyarı ya da hata listesi içeren bildirim 8 sn', () => {
    expect(bildirimSuresi({ seviye: 'uyari', ayrintilar: ['MUH-AS09 hiçbir cihaza bağlı değil'] })).toBe(8000)
    expect(bildirimSuresi({ seviye: 'hata', ayrintilar: ['L9: iki ucu da X'] })).toBe(8000)
  })

  it('listesiz uyarı/hata 7 sn', () => {
    expect(bildirimSuresi({ seviye: 'uyari' })).toBe(7000)
    expect(bildirimSuresi({ seviye: 'hata', ayrintilar: [] })).toBe(7000)
  })
})

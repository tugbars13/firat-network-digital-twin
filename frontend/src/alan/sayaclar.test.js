import { expect, it } from 'vitest'
import { sayaclariHazirla } from './sayaclar.js'

it('Fırat özeti: 25 SPOF, 11 yedeksiz, 9 aşım, 0 çevrimdışı (doğrulama raporuyla aynı)', () => {
  const s = sayaclariHazirla({ spof: 25, yedeksiz_bina: 11, asiri_abonelik_20_1: 9, cevrimdisi_bina: 0 })
  expect(s.map((x) => [x.anahtar, x.deger, x.durum])).toEqual([
    ['spof', 25, 'hata'], ['yedeksiz_bina', 11, 'uyari'], ['asiri_abonelik_20_1', 9, 'uyari'], ['cevrimdisi_bina', 0, 'iyi'],
  ])
})

it('özet yoksa sayaçlar "bilinmiyor" (çökmez)', () => {
  expect(sayaclariHazirla(undefined).every((x) => x.durum === 'bilinmiyor' && x.deger === null)).toBe(true)
})

import { expect, it } from 'vitest'
import { BOS_SIMULASYON, binaDurumu, simulasyonIndirgeyici as f } from './simulasyon.js'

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

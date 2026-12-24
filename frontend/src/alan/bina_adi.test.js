import { expect, it } from 'vitest'
import { adsizMi, binaEtiketi } from './bina_adi.js'

it('adsız yapının etiketi yok', () => {
  expect(adsizMi({ ad: 'Adsız yapı' })).toBe(true)
  expect(binaEtiketi({ kod: 'B012', ad: 'Adsız yapı' })).toBeNull()
})

it('ağ binasında kod, kodu sistemin verdiği adlı binada ad (uzunsa kısaltılır)', () => {
  expect(binaEtiketi({ kod: 'VET', ad: 'Veteriner Fakültesi' })).toBe('VET')
  expect(binaEtiketi({ kod: 'BIDB', ad: 'Bilgi İşlem' })).toBe('BIDB')
  expect(binaEtiketi({ kod: 'B151', ad: 'Kütüphane' })).toBe('Kütüphane')
  const uzun = binaEtiketi({ kod: 'B020', ad: 'Firat Universitesi Idari ve Iktisadi Bilimler Fakultesi' })
  expect(uzun).toHaveLength(34)
  expect(uzun.endsWith('…')).toBe(true)
})

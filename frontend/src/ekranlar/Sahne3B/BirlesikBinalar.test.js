// Birleşik ağda (kapsam dışı binalar tek mesh) tıklanan üçgenin binası ve kenar çizgisinin köşe kararı (14 Aralık).
import { describe, expect, it } from 'vitest'
import { binaBul, birikimliUcgenler } from './BirlesikBinalar.jsx'
import { koseMi } from '../../alan/sahne3b.js'

describe('üçgen → bina', () => {
  const b = birikimliUcgenler([{ kod: 'A', ucgen: 10 }, { kod: 'B', ucgen: 4 }, { kod: 'C', ucgen: 6 }])
  it('birikimli sınırlar', () => expect(b).toEqual([{ kod: 'A', son: 10 }, { kod: 'B', son: 14 }, { kod: 'C', son: 20 }]))
  it.each([[0, 'A'], [9, 'A'], [10, 'B'], [13, 'B'], [14, 'C'], [19, 'C']])('üçgen %i → %s', (u, kod) => {
    expect(binaBul(b, u)).toBe(kod)
  })
  it('boş liste null', () => expect(binaBul([], 0)).toBeNull())
})

describe('köşe dikmesi', () => {
  it('dik köşe köşedir; düz kenardaki ara nokta değildir; aynı nokta değildir', () => {
    expect(koseMi([0, 0], [10, 0], [10, 10])).toBe(true)
    expect(koseMi([0, 0], [10, 0], [20, 0.5])).toBe(false)
    expect(koseMi([0, 0], [0, 0], [10, 0])).toBe(false)
  })
})

import { describe, expect, it } from 'vitest'
import { etiketYerlesimi } from './etiket_yerlesimi.js'

const e = (kod, x, y, ek = {}) => ({ kod, x, y, genislik: 60, yukseklik: 16, mesafe: 1000, vurgulu: false, ikincil: false, ...ek })

describe('etiketYerlesimi', () => {
  it('çakışmayan etiketler yerinde', () => {
    expect([...etiketYerlesimi([e('A', 100, 100), e('B', 300, 100)])]).toEqual([['A', 0], ['B', 0]])
  })
  it('ağ binası hiç gizlenmez: çakışan yukarı kayar, hiçbiri üst üste binmez', () => {
    const liste = Array.from({ length: 15 }, (_, i) => e(`N${i}`, 100 + (i % 4) * 10, 200 + i * 3))
    const y = etiketYerlesimi(liste)
    expect(y.size).toBe(15)
    const son = liste.map((a) => a.y - y.get(a.kod)).sort((a, b) => a - b)
    son.slice(1).forEach((v, i) => expect(v - son[i]).toBeGreaterThanOrEqual(16))
    expect(Math.min(...y.values())).toBe(0)
  })
  it('ikincil: yer varsa görünür, ağ adıyla çakışırsa gizlenir (daha yakın olsa da); iki ikincilden yakın olan kalır', () => {
    expect([...etiketYerlesimi([e('AG', 100, 100), e('I', 110, 100, { ikincil: true, mesafe: 1 })]).keys()]).toEqual(['AG'])
    const i = etiketYerlesimi([e('UZAK', 100, 100, { ikincil: true }), e('YAKIN', 105, 100, { ikincil: true, mesafe: 5 })])
    expect([...i.keys()]).toEqual(['YAKIN'])
  })
  it('seçili ikincil her zaman görünür ve yerinde kalır; ağ adı ona yer verir ama gizlenmez', () => {
    const y = etiketYerlesimi([e('AG', 100, 100), e('S', 100, 100, { ikincil: true, vurgulu: true })])
    expect(y.get('S')).toBe(0)
    expect(y.get('AG')).toBeGreaterThan(0)
  })
})

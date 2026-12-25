import { describe, expect, it } from 'vitest'
import { etiketYerlesimi, ikincilMi } from './etiket_yerlesimi.js'

const EKRAN = { genislik: 1000, yukseklik: 600 }
const yerlestir = (l) => etiketYerlesimi(l, EKRAN)
const e = (kod, x, y, ek = {}) => ({ kod, x, y, genislik: 60, yukseklik: 16, mesafe: 1000, vurgulu: false, ikincil: false, ...ek })

describe('etiketYerlesimi', () => {
  it('çakışmayan etiketler yerinde', () => {
    expect([...yerlestir([e('A', 100, 100), e('B', 300, 100)])]).toEqual([['A', { x: 0, y: 0 }], ['B', { x: 0, y: 0 }]])
  })
  it('ağ binası gizlenmez: çakışan yukarı kayar, hiçbiri üst üste binmez', () => {
    const liste = Array.from({ length: 15 }, (_, i) => e(`N${i}`, 100 + (i % 4) * 10, 400 + i * 3))
    const y = yerlestir(liste)
    expect(y.size).toBe(15)
    const son = liste.map((a) => a.y - y.get(a.kod).y).sort((a, b) => a - b)
    son.slice(1).forEach((v, i) => expect(v - son[i]).toBeGreaterThanOrEqual(16))
    expect(Math.min(...[...y.values()].map((k) => k.y))).toBe(0)
  })
  it('ikincil: yer varsa görünür, ağ adıyla çakışırsa gizlenir (daha yakın olsa da); iki ikincilden yakın olan kalır', () => {
    expect([...yerlestir([e('AG', 100, 100), e('I', 110, 100, { ikincil: true, mesafe: 1 })]).keys()]).toEqual(['AG'])
    const i = yerlestir([e('UZAK', 100, 100, { ikincil: true }), e('YAKIN', 105, 100, { ikincil: true, mesafe: 5 })])
    expect([...i.keys()]).toEqual(['YAKIN'])
  })
  it('seçili ikincil her zaman görünür ve yerinde kalır; ağ adı ona yer verir ama gizlenmez', () => {
    const y = yerlestir([e('AG', 100, 100), e('S', 100, 100, { ikincil: true, vurgulu: true })])
    expect(y.get('S')).toEqual({ x: 0, y: 0 })
    expect(y.get('AG').y).toBeGreaterThan(0)
  })
  it('kenardan taşan etiket içeri çekilir; ortası ekran dışındaysa gizlenir', () => {
    const y = yerlestir([e('SOL', 5, 100), e('SAG', 995, 100), e('UST', 500, 2), e('DISARIDA', -5, 300)])
    expect(y.get('SOL').x).toBe(27)                 // sol kenarı 2 px'te
    expect(y.get('SAG').x).toBe(-27)
    expect(y.get('UST').y).toBe(-8)                 // aşağı
    expect(y.has('DISARIDA')).toBe(false)
  })
})

describe('ikincilMi', () => {
  it('ağ dışı ve hizmet binası ikincil; akademik/idari ve kritik değil', () => {
    expect(ikincilMi({ ag_kapsaminda: false })).toBe(true)
    expect(ikincilMi({ ag_kapsaminda: true, hizmet_binasi: true })).toBe(true)
    expect(ikincilMi({ ag_kapsaminda: true, hizmet_binasi: false })).toBe(false)
    expect(ikincilMi({ kod: 'MUH' })).toBe(false)   // eski yanıt / CSV
  })
})

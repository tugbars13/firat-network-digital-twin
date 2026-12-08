import { describe, expect, it } from 'vitest'
import { OLCU, binaListesi, cubukDuzeni, eksenUstu, oranMetni } from './analiz.js'

describe('eksen üst sınırı', () => {
  it('en büyük değeri aşan ilk 5 katı; eşik de hesaba girer', () => {
    expect(eksenUstu([39.4, 1.2], 20)).toBe(40)
    expect(eksenUstu([1.2], 20)).toBe(25)               // eşik çizgisi kenara yapışmaz
    expect(eksenUstu([40], 20)).toBe(45)
    expect(eksenUstu([], undefined)).toBe(5)
  })
})

describe('çubuk düzeni (ölçekleme)', () => {
  const satirlar = [{ bina: 'MUH', oran: 39.4, asim: true }, { bina: 'X', oran: 10, asim: false }, { bina: 'Z', oran: 0, asim: false }]
  const d = cubukDuzeni(satirlar, 20)
  const cizim = OLCU.genislik - OLCU.sol - OLCU.sag

  it('değer doğrusal ölçeklenir: 0 sol kenarda, eksen üstü sağ kenarda; eşik çizgisi ortada (40 üstünde 20)', () => {
    expect(d.ust).toBe(40)
    expect(d.x(0)).toBe(OLCU.sol)
    expect(d.x(40)).toBe(OLCU.sol + cizim)
    expect(d.esikX).toBeCloseTo(OLCU.sol + cizim / 2)
  })

  it('backend sırası korunur; çubuk boyu orantılı, etiket çubuğun ucunda; satırlar alt alta', () => {
    expect(d.cubuklar.map((c) => c.bina)).toEqual(['MUH', 'X', 'Z'])
    expect(d.cubuklar[0].boy).toBeCloseTo(cizim * 39.4 / 40)
    expect(d.cubuklar[1].boy).toBeCloseTo(cizim / 4)
    expect(d.cubuklar[2].boy).toBe(0)
    expect(d.cubuklar[0].etiketX).toBeCloseTo(OLCU.sol + d.cubuklar[0].boy + 6)
    expect(d.cubuklar[1].y - d.cubuklar[0].y).toBe(OLCU.satir)
    expect(d.cubuklar[0]).toMatchObject({ bina: 'MUH', asim: true })     // backend alanları olduğu gibi
    expect(d.yukseklik).toBe(OLCU.ust + 3 * OLCU.satir + OLCU.alt)
  })

  it('eksen işaretleri 0, ¼, ½, ¾ ve üst sınırda', () => {
    expect(d.tikler.map((t) => t.deger)).toEqual([0, 10, 20, 30, 40])
  })

  it('negatif ya da boş veri çizimi bozmaz', () => {
    expect(cubukDuzeni([{ bina: 'N', oran: -3 }], 20).cubuklar[0].boy).toBe(0)
    expect(cubukDuzeni(undefined, 20).cubuklar).toEqual([])
  })
})

describe('metinler', () => {
  it('oran Türkçe ondalık; bina listesi', () => {
    expect([oranMetni(39.4), oranMetni(20)]).toEqual(['39,4', '20,0'])
    expect([binaListesi([]), binaListesi(['AKM', 'ECZ'])]).toEqual(['—', 'AKM, ECZ'])
  })
})

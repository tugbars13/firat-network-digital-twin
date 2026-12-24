// alan/harita_kontrol.js: 3B gezinme kuralları (ADR-037): tekerlek normalizasyonu, yumuşatma, sınırlar, pusula.
import { describe, expect, it } from 'vitest'
import {
  EN_YAKIN_M, IPUCU_ANAHTARI, OLAY_SINIRI_PX, PINCH_ORANI, TEKERLEK_ORANI, hedefiSinirla, ipucuKapaliMi, ipucuKapat,
  kaydirmaKutusu, kuzeyeDonuk, noktayaYakinlas, pusulaAcisi, sinirliOlcek, surukleme, tekerlekAdimi, yumusakAdim,
} from './harita_kontrol.js'

describe('tekerlek normalizasyonu', () => {
  it('fare çentiği (~100 px) ≈ %25; yön: aşağı uzaklaştır, yukarı yakınlaştır', () => {
    expect(Math.exp(tekerlekAdimi({ deltaY: 100 }))).toBeCloseTo(1.249, 2)
    expect(tekerlekAdimi({ deltaY: -100 })).toBeCloseTo(-100 * TEKERLEK_ORANI)
  })
  it('satır ve sayfa modu piksele çevrilir (Firefox)', () => {
    expect(tekerlekAdimi({ deltaY: 3, deltaMode: 1 })).toBeCloseTo(48 * TEKERLEK_ORANI)
    expect(tekerlekAdimi({ deltaY: 1, deltaMode: 2 })).toBeCloseTo(OLAY_SINIRI_PX * TEKERLEK_ORANI)   // sınırlı
  })
  it('trackpad: küçük ve sık olaylar küçük adım; toplamı tek çentiğe denk', () => {
    const tek = tekerlekAdimi({ deltaY: 4 })
    expect(tek).toBeLessThan(0.01)
    const yirmiBes = Array.from({ length: 25 }, () => tekerlekAdimi({ deltaY: 4 })).reduce((a, b) => a + b)
    expect(yirmiBes).toBeCloseTo(tekerlekAdimi({ deltaY: 100 }))
  })
  it('pinch (ctrlKey) daha hassas; olay başına sınır hızlı tekerleği sıçratmaz', () => {
    expect(tekerlekAdimi({ deltaY: -5, ctrlKey: true })).toBeCloseTo(-5 * PINCH_ORANI)
    expect(tekerlekAdimi({ deltaY: 5000 })).toBe(OLAY_SINIRI_PX * TEKERLEK_ORANI)
  })
  it('deltaY yoksa adım 0', () => expect(tekerlekAdimi({})).toBe(0))
})

describe('yumuşatma', () => {
  it('60 fps: her karede bekleyenin bir kısmı; ~10 karede %90+', () => {
    let kalan = 0.3
    for (let i = 0; i < 10; i++) kalan -= yumusakAdim(kalan, 1 / 60)
    expect(kalan / 0.3).toBeLessThan(0.1)
  })
  it('kare hızından bağımsız: 30 fps\'de 5 kare ≈ 60 fps\'de 10 kare', () => {
    const uygula = (dt, n) => { let k = 1; for (let i = 0; i < n; i++) k -= yumusakAdim(k, dt); return k }
    expect(uygula(1 / 30, 5)).toBeCloseTo(uygula(1 / 60, 10), 6)
  })
  it('çok küçük artık tek seferde biter; uzun kare (sekme arkada) 0,1 sn ile sınırlı', () => {
    expect(yumusakAdim(5e-5, 1 / 60)).toBe(5e-5)
    expect(yumusakAdim(1, 5)).toBeCloseTo(yumusakAdim(1, 0.1))
  })
})

describe('sınırlar', () => {
  it('mesafe en yakın/en uzak dışına çıkmaz', () => {
    expect(sinirliOlcek(100, 0.1, EN_YAKIN_M, 2000) * 100).toBeCloseTo(EN_YAKIN_M)
    expect(sinirliOlcek(1500, 2, 18, 2000) * 1500).toBeCloseTo(2000)
    expect(sinirliOlcek(500, 0.8, 18, 2000)).toBe(0.8)
  })
  it('imlece yakınlaşma: imleç noktası sabit, kamera ve hedef ona doğru', () => {
    const y = noktayaYakinlas([0, 100, 100], [0, 0, 0], [50, 0, 0], 0.5)
    expect(y).toEqual({ kamera: [25, 50, 50], hedef: [25, 0, 0] })
    expect(noktayaYakinlas([1, 2, 3], [4, 5, 6], [7, 8, 9], 1)).toEqual({ kamera: [1, 2, 3], hedef: [4, 5, 6] })
  })
  it('kaydırma kutusu: hedef kutuda kalır, kamera aynı miktar kayar', () => {
    const kutu = kaydirmaKutusu({ minX: -100, maxX: 100, minZ: -50, maxZ: 50 }, 0)
    expect(hedefiSinirla([500, 3, -80], kutu)).toEqual({ hedef: [100, 3, -50], kayma: [-400, 0, 30] })
    expect(hedefiSinirla([0, 0, 0], kutu).kayma).toEqual([0, 0, 0])
    expect(kaydirmaKutusu({ minX: 0, maxX: 10, minZ: 0, maxZ: 10 })).toEqual({ minX: -300, maxX: 310, minZ: -300, maxZ: 310 })
  })
})

describe('pusula', () => {
  it('kamera güneyde → 0 (kuzey yukarı); doğuda → 90; batıda → 270', () => {
    expect(pusulaAcisi([0, 50, 100], [0, 0, 0])).toBeCloseTo(0)
    expect(pusulaAcisi([100, 50, 0], [0, 0, 0])).toBeCloseTo(90)
    expect(pusulaAcisi([-100, 50, 0], [0, 0, 0])).toBeCloseTo(270)
  })
  it('kuzeye dönük konum: mesafe ve yükseklik aynı, açı 0', () => {
    const k = kuzeyeDonuk([100, 50, 0], [10, 0, 10])
    expect(k[0]).toBe(10); expect(k[1]).toBe(50); expect(k[2]).toBeCloseTo(10 + Math.hypot(90, 10))
    expect(pusulaAcisi(k, [10, 0, 10])).toBeCloseTo(0)
  })
})

describe('tıklama/sürükleme ve ipucu', () => {
  it('5 px üstü sürüklemedir', () => {
    expect(surukleme(2)).toBe(false); expect(surukleme(undefined)).toBe(false); expect(surukleme(40)).toBe(true)
  })
  it('ipucu kapatılınca hatırlanır; depo hata verse de çökmez', () => {
    const m = new Map()
    const depo = { getItem: (k) => m.get(k) ?? null, setItem: (k, v) => m.set(k, v) }
    expect(ipucuKapaliMi(depo)).toBe(false)
    ipucuKapat(depo)
    expect(m.get(IPUCU_ANAHTARI)).toBe('1'); expect(ipucuKapaliMi(depo)).toBe(true)
    const bozuk = { getItem: () => { throw new Error('yasak') }, setItem: () => { throw new Error('yasak') } }
    expect(ipucuKapaliMi(bozuk)).toBe(false)
    expect(() => ipucuKapat(bozuk)).not.toThrow()
  })
})

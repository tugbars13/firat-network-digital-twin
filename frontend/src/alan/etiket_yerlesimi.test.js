import { describe, expect, it } from 'vitest'
import { binaPayi, gorunenEtiketler, seviyesi } from './etiket_yerlesimi.js'

const EKRAN = { genislik: 1000, yukseklik: 600 }
const PAY = { ust: 12, alt: 12, yan: 12 }
const e = (kod, x, y, ek = {}) => ({ kod, x, y, pay: PAY, genislik: 60, yukseklik: 16, seviye: 1, oncelik: 2, alan: 100, secili: false, ...ek })
const yerlestir = (...l) => Object.fromEntries(gorunenEtiketler(l, EKRAN))
const [UST, ALT, SAG, SOL] = [[0, -20], [0, 20], [42, 0], [-42, 0]]
// Aynı noktadaki n bina: ilk dördü dört konuma yerleşir, sonrası gizlenir
const yigin = (...ekler) => yerlestir(...ekler.map((ek, i) => e(`N${i}`, 500, 300, ek)))

describe('gorunenEtiketler', () => {
  it('yer varsa binanın üstünde', () => {
    expect(yerlestir(e('A', 100, 100), e('B', 300, 100))).toEqual({ A: UST, B: UST })
  })
  it('doluysa sırayla alt, sağ, sol; dördü de doluysa gizlenir (başka konum yok)', () => {
    expect(yigin({ alan: 5 }, { alan: 4 }, { alan: 3 }, { alan: 2 }, { alan: 1 })).toEqual({ N0: UST, N1: ALT, N2: SAG, N3: SOL })
  })
  it('önce küçük seviye, sonra öncelik (çekirdek, dağıtım), sonra büyük bina yerleşir', () => {
    expect(yigin({ seviye: 2, oncelik: 0, alan: 9000 }, { alan: 800 }, { oncelik: 1, alan: 5 }, { oncelik: 0, alan: 1 }, { alan: 700 }))
      .toEqual({ N3: UST, N2: ALT, N1: SAG, N4: SOL })
  })
  it('sonuç listenin sırasına bağlı değil', () => {
    expect(yerlestir(e('B', 100, 100), e('A', 120, 100))).toEqual(yerlestir(e('A', 120, 100), e('B', 100, 100)))
  })
  it('kenardan taşan konum atlanır; dördü de taşıyorsa gizlenir', () => {
    expect(yerlestir(e('UST', 500, 10))).toEqual({ UST: ALT })
    expect(yerlestir(e('SOL', 10, 300))).toEqual({ SOL: SAG })
    expect(yerlestir(e('DISARIDA', -200, 300))).toEqual({})
  })
  it('seçili önce yerleşir ve hiç gizlenmez', () => {
    expect(yigin({ oncelik: 0 }, { seviye: 3, secili: true })).toEqual({ N1: UST, N0: ALT })
    expect(yerlestir(e('S', -200, 300, { secili: true }))).toEqual({ S: UST })
  })
  it('yerleşen etiketler hiçbir zaman üst üste binmez', () => {
    const l = Array.from({ length: 60 }, (_, i) => e(`K${i}`, 200 + ((i * 37) % 400), 150 + ((i * 53) % 250), { alan: i, seviye: 1 + (i % 3) }))
    const k = gorunenEtiketler(l, EKRAN)
    const kutu = l.filter((x) => k.has(x.kod)).map((x) => [x.x + k.get(x.kod)[0], x.y + k.get(x.kod)[1]])
    expect(kutu.length).toBeGreaterThan(10)
    kutu.forEach((a, i) => kutu.slice(i + 1).forEach((b) => expect(Math.abs(a[0] - b[0]) >= 60 || Math.abs(a[1] - b[1]) >= 16).toBe(true)))
  })
})

it('binaPayi: binanın ekrandaki yarı boyu, 5–14 px arasında', () => {
  expect([binaPayi(400, 1), binaPayi(0, 1), binaPayi(1e6, 1)]).toEqual([10, 5, 14])
})

it('seviyesi: backend alanı; yoksa 1', () => {
  expect([seviyesi({ etiket_seviyesi: 3 }), seviyesi({})]).toEqual([3, 1])
})

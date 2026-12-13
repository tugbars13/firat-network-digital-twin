import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { binalar } from '../test/firat_verisi.js'
import { halkaYerelMetre } from '../ekranlar/Sahne3B/geo3d.js'
import { enlemBoylamMetre } from './geo.js'
import {
  HEDEF_OLCEK, KUTU_CATI_ESIGI, adliBinaMi, kameraUzakligi, binaOlcekleri, gercekSekilMi, gorunurEtiketler, kutuDolulugu,
  noktaIcinde, parcaCatiCinsi, sinirHalkalari,
} from './sahne3b.js'

// Yerel metrede dikdörtgen (eksen hizalı) ve döndürülmüş dikdörtgen
const dikdortgen = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]
const dondur = (pts, aci) => pts.map(([x, y]) => [x * Math.cos(aci) - y * Math.sin(aci), x * Math.sin(aci) + y * Math.cos(aci)])
const taslak = (kod, pts, gercek = false) => {
  const ank = pts.reduce((s, p) => [s[0] + p[0] / pts.length, s[1] + p[1] / pts.length], [0, 0])
  return { kod, gercek, ankE: ank[0], ankN: ank[1], parcalarHam: [{ disYerel: pts }] }
}

describe('ölçek: şekil kaynağına göre', () => {
  it('kaynak OpenStreetMap ise gerçek şekil; temsilî şablon ve kutu değil', () => {
    expect(gercekSekilMi({ properties: { kaynak: 'OpenStreetMap' } })).toBe(true)
    expect(gercekSekilMi({ properties: { kaynak: 'temsilî (tür şablonu)' } })).toBe(false)
    expect(gercekSekilMi(null)).toBe(false)
  })

  it('uzak temsilî bina 1.6x; OSM şekli komşusu olmasa da 1.0x', () => {
    const o = binaOlcekleri([taslak('T', dikdortgen(0, 0, 40, 20)), taslak('O', dikdortgen(500, 0, 40, 20), true)])
    expect(o).toEqual({ T: HEDEF_OLCEK, O: 1.0 })
  })

  it('yakın iki temsilî bina en az 8 m kalacak kadar büyür; gerçekte çakışan küçültülmez (1.0x)', () => {
    const o = binaOlcekleri([taslak('A', dikdortgen(0, 0, 40, 20)), taslak('B', dikdortgen(50, 0, 40, 20))])
    expect(o.A).toBeGreaterThan(1.0)
    expect(o.A).toBeLessThan(HEDEF_OLCEK)
    const c = binaOlcekleri([taslak('A', dikdortgen(0, 0, 40, 20)), taslak('B', dikdortgen(42, 0, 40, 20))])
    expect(c).toEqual({ A: 1.0, B: 1.0 })
  })

  it('Fırat: 17 temsilî binanın ölçeği 13 Aralık öncesiyle aynı; OSM şekilli EGT, TEK, KUT gerçek ölçek', () => {
    const geo = JSON.parse(readFileSync(resolve(process.cwd(), '../data/bina_sekilleri.geojson'), 'utf8'))
    const byKod = Object.fromEntries(binalar.map((b) => [b.kod, b]))
    const merkez = byKod.BIDB
    const t = geo.features.map((f) => {
      const parcalarHam = f.properties.parcalar.map((pp) => ({ disYerel: halkaYerelMetre(pp.d_poligon, merkez) }))
      const [ankE, ankN] = gercekSekilMi(f)
        ? [0, 1].map((i) => parcalarHam.flatMap((p) => p.disYerel).reduce((s, p, _, a) => s + p[i] / a.length, 0))
        : enlemBoylamMetre(byKod[f.properties.kod].enlem, byKod[f.properties.kod].boylam, merkez)
      return { kod: f.properties.kod, gercek: gercekSekilMi(f), ankE, ankN, parcalarHam }
    })
    const o = binaOlcekleri(t)
    // Önce (eski Sahne3B hesabı, OSM şekilleri de büyütülürken; 13 Aralık): temsilî binalarda aynı değerler.
    // MUH, AKM, IIBF, SUR 1.0: komşusuyla gerçek boyutta bile 8 m'den yakın (çakışma testi listeler).
    const temsili = Object.fromEntries(Object.entries(o).filter(([k]) => !['EGT', 'TEK', 'KUT'].includes(k))
      .map(([k, v]) => [k, Number(v.toFixed(3))]))
    expect(temsili).toEqual({
      BIDB: 1.6, REK: 1.6, MUH: 1, ILH: 1.6, ECZ: 1.6, MIM: 1.6, AKM: 1, MUZ: 1.6, SPB: 1.6, IIBF: 1,
      SAG: 1.058, SUR: 1, YEM: 1.01, FEN: 1.6, VET: 1.6, ITB: 1.6, TIP: 1.6,
    })
    expect([o.EGT, o.TEK, o.KUT]).toEqual([1, 1, 1])
  })
})

describe('çatı: sınır kutusunu doldurmayan parçada şeklin üstüne düz', () => {
  it('eksen hizalı dikdörtgen kutuyu doldurur: istenen çatı (kiremit) kalır', () => {
    expect(kutuDolulugu(dikdortgen(0, 0, 60, 15))).toBeCloseTo(1, 6)
    expect(parcaCatiCinsi(dikdortgen(0, 0, 60, 15), 'kiremit')).toBe('kiremit')
  })

  it('B55 gibi çapraz, ince uzun parça: kutunun küçük bir kısmı, çatı şekil (eskiden kutu boyu kiremit)', () => {
    const capraz = dondur(dikdortgen(-60, -6, 120, 12), Math.PI / 4)
    expect(kutuDolulugu(capraz)).toBeLessThan(0.3)
    expect(parcaCatiCinsi(capraz, 'kiremit')).toBe('sekil')
    expect(parcaCatiCinsi(capraz, 'duz')).toBe('sekil')
  })

  it('L biçimli parça da şekil çatısı alır; eşik 0.95', () => {
    const L = [[0, 0], [40, 0], [40, 10], [10, 10], [10, 40], [0, 40]]
    expect(kutuDolulugu(L)).toBeCloseTo(700 / 1600, 6)
    expect(parcaCatiCinsi(L, 'duz')).toBe('sekil')
    expect(KUTU_CATI_ESIGI).toBe(0.95)
  })
})

describe('etiketler: itilmez, çakışan gizlenir', () => {
  const e = (kod, x, y, ek = {}) => ({ kod, x, y, genislik: 30, yukseklik: 16, mesafe: 1000, adli: true, vurgulu: false, ...ek })

  it('adsız ("Bina 12") ve adlı binalar', () => {
    expect(adliBinaMi('Eğitim Fakültesi A Blok')).toBe(true)
    expect(adliBinaMi('Bina 12')).toBe(false)
    expect(adliBinaMi(' Bina 7 ')).toBe(false)
    expect(adliBinaMi('Bina Yönetimi')).toBe(true)
    expect(adliBinaMi('')).toBe(false)
  })

  it('uzakta adsız gizli, yakında görünür; çakışmayan adlılar hep görünür', () => {
    const adaylar = [e('A', 100, 100), e('B', 300, 100), e('X', 500, 100, { adli: false })]
    expect([...gorunurEtiketler(adaylar)].sort()).toEqual(['A', 'B'])
    const yakin = adaylar.map((a) => ({ ...a, mesafe: 200 }))
    expect([...gorunurEtiketler(yakin)].sort()).toEqual(['A', 'B', 'X'])
  })

  it('çakışan etiket itilmez, gizlenir: kameraya yakın olan kalır; seçili/üzerine gelinen her zaman görünür', () => {
    const adaylar = [e('UZAK', 100, 100, { mesafe: 900 }), e('YAKIN', 110, 105, { mesafe: 800 })]
    expect([...gorunurEtiketler(adaylar)]).toEqual(['YAKIN'])
    const secili = [adaylar[0], { ...adaylar[1] }, e('S', 105, 100, { adli: false, vurgulu: true })]
    expect(gorunurEtiketler(secili).has('S')).toBe(true)
    expect(gorunurEtiketler(secili).has('YAKIN')).toBe(false)
  })
})

describe('kampüs sınırı', () => {
  const kare = [[0, 0], [10, 0], [10, 10], [0, 10]]
  it('nokta içinde mi', () => {
    expect(noktaIcinde([5, 5], kare)).toBe(true)
    expect(noktaIcinde([15, 5], kare)).toBe(false)
  })
  it('Polygon ve MultiPolygon dış halkaları; sınır yoksa boş', () => {
    const d = (h) => h.map(([x, y]) => [x * 2, y * 2])
    const poli = { geometry: { type: 'Polygon', coordinates: [[...kare, kare[0]], [[1, 1], [2, 1], [2, 2]]] } }
    expect(sinirHalkalari(poli, d)).toEqual([d([...kare, kare[0]])])
    const coklu = { geometry: { type: 'MultiPolygon', coordinates: [[kare], [kare]] } }
    expect(sinirHalkalari(coklu, d)).toHaveLength(2)
    expect(sinirHalkalari(null, d)).toEqual([])
  })
})

describe('Tüm kampüs kamerası: izdüşümle sığdırma', () => {
  const yon = [0.5, Math.SQRT1_2, 0.5]
  // 2 km x 1 km'ye yayılmış, alçak binalar (köşe noktaları)
  const noktalar = [[-1000, 0, -500], [1000, 0, -500], [1000, 0, 500], [-1000, 0, 500], [0, 20, 0]]
  const izdus = (D, enBoy) => {
    const tanD = Math.tan((38 * Math.PI) / 360)
    const ileri = yon.map((v) => -v)
    const sag = [ileri[1] * 0 - ileri[2] * 1, ileri[2] * 0 - ileri[0] * 0, ileri[0] * 1 - ileri[1] * 0]
    const u = Math.hypot(...sag); const r = sag.map((v) => v / u)
    const yuk = [r[1] * ileri[2] - r[2] * ileri[1], r[2] * ileri[0] - r[0] * ileri[2], r[0] * ileri[1] - r[1] * ileri[0]]
    return Math.max(...noktalar.map((p) => {
      const d = p.map((v, i) => v - yon[i] * D)
      const z = d.reduce((t, v, i) => t + v * ileri[i], 0)
      const x = d.reduce((t, v, i) => t + v * r[i], 0) / (z * tanD * enBoy)
      const y = d.reduce((t, v, i) => t + v * yuk[i], 0) / (z * tanD)
      return Math.max(Math.abs(x), Math.abs(y))
    }))
  }
  it('bütün noktalar ekranın %90 içinde ve en az bir nokta kenarda (gereğinden uzak değil)', () => {
    const D = kameraUzakligi({ noktalar, hedef: [0, 0, 0], yon, fovDerece: 38, enBoy: 1.4 })
    expect(izdus(D, 1.4)).toBeLessThanOrEqual(0.9 + 1e-6)
    expect(izdus(D, 1.4)).toBeGreaterThan(0.89)
  })
  it('geniş ekranda daha yakın; eski küre hesabından (yarıçap / sin(FOV/2)) yakın', () => {
    const genis = kameraUzakligi({ noktalar, hedef: [0, 0, 0], yon, fovDerece: 38, enBoy: 1.8 })
    const dar = kameraUzakligi({ noktalar, hedef: [0, 0, 0], yon, fovDerece: 38, enBoy: 1.0 })
    expect(genis).toBeLessThan(dar)
    const kure = (Math.hypot(1000, 500) / Math.sin((19 * Math.PI) / 180)) * 1.08
    expect(genis).toBeLessThan(kure)
  })
})

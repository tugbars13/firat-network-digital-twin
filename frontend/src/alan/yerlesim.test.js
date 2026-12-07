// Mantıksal yerleşim (alan/yerlesim.js): Fırat verisiyle ve küçük genel bir kampüsle.
import { describe, expect, it } from 'vitest'
import { binalar, cihazlar, baglantilar } from '../test/firat_verisi.js'
import { OLCU, kabloStili, mantiksalGorunum } from './yerlesim.js'

const tumBinalar = new Set(binalar.map((b) => b.kod))
const tumSwitchler = new Set(cihazlar.filter((d) => d.tur !== 'AP').map((d) => d.kod))
const hepsiAcik = () => mantiksalGorunum(binalar, cihazlar, baglantilar,
  { acikGruplar: tumBinalar, acikAp: tumSwitchler })

// mutlak dikdörtgenler (çocuk konumu ebeveyne göredir)
function dikdortgenler(nodes) {
  const id = Object.fromEntries(nodes.map((n) => [n.id, n]))
  return nodes.map((n) => {
    const e = n.parentId ? id[n.parentId].position : { x: 0, y: 0 }
    return { id: n.id, ebeveyn: n.parentId, x: e.x + n.position.x, y: e.y + n.position.y, g: n.width, h: n.height, type: n.type }
  })
}
const cakisir = (a, b) => a.x < b.x + b.g && b.x < a.x + a.g && a.y < b.y + b.h && b.y < a.y + a.h

describe('kapalı (açılış) görünümü', () => {
  const v = mantiksalGorunum(binalar, cihazlar, baglantilar)

  it('2 çekirdek + 3 dağıtım + 20 bina grubu = 25 düğüm; bina içi hatlar gizli, dış hatlar birleşik', () => {
    expect(v.nodes).toHaveLength(25)
    expect(v.nodes.filter((n) => n.type === 'grup')).toHaveLength(20)
    expect(v.ozet).toEqual({ gorunenCihaz: 5, toplamCihaz: 733, gorunenBaglanti: 7, toplamBaglanti: 763 })
    // her kenarın ucu var olan bir düğüm
    const idler = new Set(v.nodes.map((n) => n.id))
    v.edges.forEach((e) => { expect(idler.has(e.source) && idler.has(e.target)).toBe(true) })
    // MUH grubunun dışarıya iki hattı: birincil MUH-DS01'e, yedek TEK-DS01'e
    const muh = v.edges.filter((e) => e.source === 'grup:MUH' || e.target === 'grup:MUH')
    expect(muh.map((e) => [e.source, e.target, e.data.stil.kesikli]).sort()).toEqual(
      [['MUH-DS01', 'grup:MUH', false], ['TEK-DS01', 'grup:MUH', true]])
  })

  it('katmanlar: çekirdek üstte, dağıtım ortada, gruplar altta', () => {
    const y = (id) => v.nodes.find((n) => n.id === id).position.y
    expect(y('BIDB-CS01')).toBeLessThan(y('MUH-DS01'))
    expect(y('MUH-DS01')).toBeLessThan(y('grup:MUH'))
  })

  it('bölgeler batıdan doğuya; her dağıtım kendi bölgesinin sütununun üstünde', () => {
    const x = (id) => v.nodes.find((n) => n.id === id).position.x
    expect(x('MUH-DS01')).toBeLessThan(x('TEK-DS01'))
    expect(x('TEK-DS01')).toBeLessThan(x('REK-DS01'))
    expect(x('grup:MUH')).toBeLessThan(x('grup:TEK'))
    expect(x('grup:TEK')).toBeLessThan(x('grup:REK'))
    // MUH-DS01'in ortası Batı sütununun içinde
    const bati = v.nodes.filter((n) => n.type === 'grup' && n.data.bolge === 'Batı')
    const orta = x('MUH-DS01') + OLCU.cihaz.g / 2
    expect(orta).toBeGreaterThanOrEqual(Math.min(...bati.map((n) => n.position.x)))
    expect(orta).toBeLessThanOrEqual(Math.max(...bati.map((n) => n.position.x + n.width)))
  })

  it('grup bilgisi: switch/AP sayısı, SPOF ve 20:1 rozetleri', () => {
    const w = mantiksalGorunum(binalar, cihazlar, baglantilar, { spof: new Set(['ILH-AS01']), asim: new Set(['MUH']) })
    const g = (b) => w.nodes.find((n) => n.id === `grup:${b}`).data
    expect([g('MUH').switchSayisi, g('MUH').apSayisi, g('MUH').asim]).toEqual([10, 64, true])
    expect(g('ILH').spofSayisi).toBe(1)
  })

  it('aynı girdi her zaman aynı çıktı (deterministik)', () => {
    expect(mantiksalGorunum(binalar, cihazlar, baglantilar)).toEqual(v)
  })
})

describe('açık görünüm', () => {
  it('her şey açık: 733 cihaz ve 763 bağlantının hepsi ayrı ayrı görünür', () => {
    const t0 = performance.now()
    const v = hepsiAcik()
    const sure = performance.now() - t0
    expect(v.ozet).toEqual({ gorunenCihaz: 733, toplamCihaz: 733, gorunenBaglanti: 763, toplamBaglanti: 763 })
    expect(v.edges).toHaveLength(763)
    expect(new Set(v.edges.map((e) => e.id)).size).toBe(763)
    console.info(`yerleşim (733 cihaz, 763 bağlantı, hepsi açık): ${sure.toFixed(1)} ms`)
    expect(sure).toBeLessThan(200)
  })

  it('hiçbir düğüm başka bir düğümle çakışmaz (gruplar birbiriyle, grup içindekiler birbiriyle)', () => {
    const d = dikdortgenler(hepsiAcik().nodes)
    for (let i = 0; i < d.length; i++) {
      for (let j = i + 1; j < d.length; j++) {
        const [a, b] = [d[i], d[j]]
        if (a.id === b.ebeveyn || b.id === a.ebeveyn) continue       // grup ve kendi içindeki
        if (cakisir(a, b)) throw new Error(`${a.id} ile ${b.id} çakışıyor`)
      }
    }
    // çocuklar grubunun içinde
    const id = Object.fromEntries(d.map((r) => [r.id, r]))
    d.filter((r) => r.ebeveyn).forEach((r) => {
      const e = id[r.ebeveyn]
      expect(r.x >= e.x && r.y >= e.y && r.x + r.g <= e.x + e.g && r.y + r.h <= e.y + e.h).toBe(true)
    })
  })

  it('açık grupta switch\'ler kod (halka) sırasıyla; AP\'ler sayaçta, sayaç açılınca tek tek', () => {
    const v = mantiksalGorunum(binalar, cihazlar, baglantilar, { acikGruplar: new Set(['MUH']) })
    const sw = v.nodes.filter((n) => n.parentId === 'grup:MUH' && n.type === 'cihaz')
    expect(sw.map((n) => n.id)).toEqual(Array.from({ length: 10 }, (_, i) => `MUH-AS${String(i + 1).padStart(2, '0')}`))
    const ys = sw.map((n) => n.position.y)
    expect([...ys].sort((a, b) => a - b)).toEqual(ys)
    const sayaclar = v.nodes.filter((n) => n.type === 'apSayac' && n.parentId === 'grup:MUH')
    expect(sayaclar.reduce((t, n) => t + n.data.sayi, 0)).toBe(64)
    expect(v.temsil['MUH-AP001']).toBe(`ap:${v.temsil['MUH-AP001'].slice(3)}`)
    // halka: 10 kenar görünür, kapanan hattı (AS10 → AS01) soldan basamaklı
    const halka = v.edges.filter((e) => e.source.startsWith('MUH-AS') && e.target.startsWith('MUH-AS'))
    expect(halka).toHaveLength(10)
    expect(halka.filter((e) => e.type === 'smoothstep')).toHaveLength(1)
    // AP kenarları switch'in sağından sayaca
    const apKenari = v.edges.find((e) => e.target === v.temsil['MUH-AP001'])
    expect([apKenari.sourceHandle, apKenari.targetHandle]).toEqual(['sag-c', 'sol-g'])
  })
})

describe('genel kampüs', () => {
  it('cihazı olmayan yeni bina boş grup olarak görünür; bölgesiz bina "Diğer" sütununda', () => {
    const b = [{ kod: 'A', ad: 'A binası', bolge: 'Kuzey', boylam: 30, enlem: 40 }, { kod: 'YENI', ad: 'Yeni', boylam: 31, enlem: 40 }]
    const c = [{ kod: 'C1', tur: 'CORE', bina: 'A' }, { kod: 'A-AS01', tur: 'ACCESS', bina: 'A', kat: 1 }]
    const l = [{ kod: 'L1', kaynak: 'A-AS01', hedef: 'C1', tur: 'BUILDING_UPLINK', yedek: false, hiz_gbps: 10 }]
    const v = mantiksalGorunum(b, c, l)
    const yeni = v.nodes.find((n) => n.id === 'grup:YENI')
    expect(yeni.data).toMatchObject({ switchSayisi: 0, apSayisi: 0, bolge: 'Diğer' })
    expect(v.edges).toHaveLength(1)
    expect(mantiksalGorunum([], [], []).nodes).toEqual([])
  })
})

describe('kablo stili', () => {
  it('renk anlamı kablo türünden, kalınlık hızdan, kesikli yedekten', () => {
    expect(kabloStili({ kablo_turu: 'Tek modlu fiber OS2 40G (binalar arası)', hiz_gbps: 40, yedek: false }))
      .toEqual({ cins: 'tek-modlu', kalinlik: 4, kesikli: false, spof: false })
    expect(kabloStili({ kablo_turu: 'Çok modlu fiber OM4 10G (bina içi)', hiz_gbps: 10, yedek: true }, true))
      .toEqual({ cins: 'cok-modlu', kalinlik: 2.5, kesikli: true, spof: true })
    expect(kabloStili({ kablo_turu: 'Bakır Cat6 1G', hiz_gbps: 1 }).cins).toBe('bakir')
    expect(kabloStili({}).cins).toBe('bilinmiyor')
  })
})

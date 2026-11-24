// Bina çakışma doğrulama testi.
//
// Sahne3B.jsx'teki ölçekleme algoritmasının AYNISINI (anchor seçimi, ikili arama ile
// güvenli ölçek, eksen-hizalı dikdörtgen kanatlar arası TAM mesafe hesabı) burada
// bağımsız olarak çalıştırır; sonucu data/bina_sekilleri.geojson + data/topoloji.csv
// üzerinden üretir. Bütün bina çiftleri için en kısa mesafeyi yazdırır; 8 m'nin altında
// çift varsa çıkış kodu 1 ile biter.
//
// Çalıştırma: node scripts/bina_cakisma_testi.mjs
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const HEDEF_OLCEK = 1.6
const MIN_BOSLUK_M = 8
const M_PER_DEG_LAT = 111320

function mPerDegLon(lat) { return 111320 * Math.cos((lat * Math.PI) / 180) }

function enlemBoylamMetre(enlem, boylam, merkez) {
  return [
    (boylam - merkez.boylam) * mPerDegLon(merkez.enlem),
    (enlem - merkez.enlem) * M_PER_DEG_LAT,
  ]
}

function halkaYerelMetre(halkaLonLat, merkez) {
  const pts = halkaLonLat.map(([lon, lat]) => enlemBoylamMetre(lat, lon, merkez))
  const [x0, y0] = pts[0], [xn, yn] = pts[pts.length - 1]
  if (pts.length > 1 && Math.abs(x0 - xn) < 1e-6 && Math.abs(y0 - yn) < 1e-6) pts.pop()
  return pts
}

function sinirKutusu(noktalar) {
  const xs = noktalar.map((p) => p[0]), ys = noktalar.map((p) => p[1])
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) }
}

function dikdortgenMesafe(a, b) {
  const dx = Math.max(0, Math.max(a.minX - b.maxX, b.minX - a.maxX))
  const dy = Math.max(0, Math.max(a.minY - b.maxY, b.minY - a.maxY))
  return Math.hypot(dx, dy)
}

function olcekliSinir(disYerel, ankE, ankN, s) {
  return sinirKutusu(disYerel.map(([x, y]) => [ankE + (x - ankE) * s, ankN + (y - ankN) * s]))
}

function ikiBinaMesafe(t1, t2, s) {
  let enKisa = Infinity
  for (const pA of t1.parcalarHam) {
    const rA = olcekliSinir(pA.disYerel, t1.ankE, t1.ankN, s)
    for (const pB of t2.parcalarHam) {
      const rB = olcekliSinir(pB.disYerel, t2.ankE, t2.ankN, s)
      const d = dikdortgenMesafe(rA, rB)
      if (d < enKisa) enKisa = d
    }
  }
  return enKisa
}

function csvOku(metin) {
  const satirlar = metin.trim().split('\n')
  const basliklar = satirlar[0].split(',')
  return satirlar.slice(1).map((s) => {
    const degerler = s.split(',')
    return Object.fromEntries(basliklar.map((b, i) => [b, degerler[i]]))
  })
}

const geojson = JSON.parse(readFileSync(path.join(ROOT, 'data', 'bina_sekilleri.geojson'), 'utf-8'))
const topoloji = csvOku(readFileSync(path.join(ROOT, 'data', 'topoloji.csv'), 'utf-8'))
const binaByKod = Object.fromEntries(topoloji.map((b) => [b.kod, b]))
const merkezBina = binaByKod.BIDB
const merkez = { enlem: Number(merkezBina.enlem), boylam: Number(merkezBina.boylam) }

const taslaklar = geojson.features.map((f) => {
  const p = f.properties
  const b = binaByKod[p.kod]
  const parcalarHam = p.parcalar.map((pp) => ({ disYerel: halkaYerelMetre(pp.d_poligon, merkez), cam: pp.cam }))
  let ankE, ankN
  if (p.kaynak === 'OpenStreetMap') {
    const tum = parcalarHam.flatMap((pp) => pp.disYerel)
    ankE = tum.reduce((s, pt) => s + pt[0], 0) / tum.length
    ankN = tum.reduce((s, pt) => s + pt[1], 0) / tum.length
  } else {
    ;[ankE, ankN] = enlemBoylamMetre(Number(b.enlem), Number(b.boylam), merkez)
  }
  return { kod: p.kod, ankE, ankN, parcalarHam }
})

const olcekByKod = {}
taslaklar.forEach((t1) => {
  let guvenli = HEDEF_OLCEK
  taslaklar.forEach((t2) => {
    if (t1 === t2) return
    if (ikiBinaMesafe(t1, t2, guvenli) >= MIN_BOSLUK_M) return
    if (ikiBinaMesafe(t1, t2, 1.0) < MIN_BOSLUK_M) { guvenli = Math.min(guvenli, 1.0); return }
    let lo = 1.0, hi = guvenli
    for (let i = 0; i < 24; i++) {
      const orta = (lo + hi) / 2
      if (ikiBinaMesafe(t1, t2, orta) >= MIN_BOSLUK_M) lo = orta; else hi = orta
    }
    guvenli = Math.min(guvenli, lo)
  })
  olcekByKod[t1.kod] = Math.max(1.0, Math.min(HEDEF_OLCEK, guvenli))
})

console.log(`${'Kod'.padEnd(6)}Ölçek`)
console.log('-'.repeat(20))
taslaklar.forEach((t) => console.log(`${t.kod.padEnd(6)}${olcekByKod[t.kod].toFixed(3)}x`))

console.log(`\n${'Çift'.padEnd(16)}En kısa mesafe (final ölçekte)`)
console.log('-'.repeat(46))
let basarisiz = []
for (let i = 0; i < taslaklar.length; i++) {
  for (let j = i + 1; j < taslaklar.length; j++) {
    const t1 = taslaklar[i], t2 = taslaklar[j]
    // her bina KENDİ final ölçeğiyle büyütülmüş olarak değerlendirilir (gerçek render durumu)
    let enKisa = Infinity
    for (const pA of t1.parcalarHam) {
      const rA = olcekliSinir(pA.disYerel, t1.ankE, t1.ankN, olcekByKod[t1.kod])
      for (const pB of t2.parcalarHam) {
        const rB = olcekliSinir(pB.disYerel, t2.ankE, t2.ankN, olcekByKod[t2.kod])
        const d = dikdortgenMesafe(rA, rB)
        if (d < enKisa) enKisa = d
      }
    }
    const cift = `${t1.kod}-${t2.kod}`
    if (enKisa < 60) console.log(`${cift.padEnd(16)}${enKisa.toFixed(1)} m`)
    if (enKisa < MIN_BOSLUK_M) basarisiz.push([cift, enKisa])
  }
}

if (basarisiz.length) {
  console.log(`\nHATA: ${basarisiz.length} çift 8 m'nin altında:`)
  basarisiz.forEach(([cift, d]) => console.log(`  ${cift}: ${d.toFixed(2)} m`))
  process.exit(1)
} else {
  console.log('\nTAMAM: hiçbir çift 8 m eşiğinin altında değil.')
}

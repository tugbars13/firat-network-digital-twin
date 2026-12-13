// Bina çakışma doğrulama testi.
//
// 3B sahnesinin ölçekleme algoritmasını (frontend/src/alan/sahne3b.js: binaOlcekleri; Sahne3B.jsx de bunu
// kullanır, kopya değil) data/bina_sekilleri.geojson + data/topoloji.csv üzerinde çalıştırır: anchor seçimi,
// temsilî şekiller için ikili aramayla güvenli ölçek, OpenStreetMap şekilleri gerçek ölçek (1.0x, 13 Aralık).
// Bütün bina çiftleri için en kısa mesafeyi yazdırır; 8 m'nin altında çift varsa çıkış kodu 1 ile biter.
//
// Çalıştırma: node scripts/bina_cakisma_testi.mjs
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'
import { MIN_BOSLUK_M, binaOlcekleri, gercekSekilMi, sinirKutusu } from '../frontend/src/alan/sahne3b.js'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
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

function dikdortgenMesafe(a, b) {
  const dx = Math.max(0, Math.max(a.minX - b.maxX, b.minX - a.maxX))
  const dy = Math.max(0, Math.max(a.minY - b.maxY, b.minY - a.maxY))
  return Math.hypot(dx, dy)
}

function olcekliSinir(disYerel, ankE, ankN, s) {
  return sinirKutusu(disYerel.map(([x, y]) => [ankE + (x - ankE) * s, ankN + (y - ankN) * s]))
}

// Tırnaklı alanları ("A, B") destekleyen CSV okuyucu. 13 Aralık'a kadar satırlar düz virgülden bölünüyordu;
// topoloji.csv'de tırnak içinde virgül olan satırlarda (BIDB, AKM, SUR, …) koordinat yanlış sütundan okunuyordu.
function csvSatiri(s) {
  const alanlar = []; let alan = ''; let tirnak = false
  for (const c of s) {
    if (c === '"') tirnak = !tirnak
    else if (c === ',' && !tirnak) { alanlar.push(alan); alan = '' }
    else alan += c
  }
  alanlar.push(alan)
  return alanlar
}

function csvOku(metin) {
  const satirlar = metin.trim().split('\n')
  const basliklar = csvSatiri(satirlar[0])
  return satirlar.slice(1).map((s) => {
    const degerler = csvSatiri(s)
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
  return { kod: p.kod, ankE, ankN, gercek: gercekSekilMi(f), parcalarHam }
})

const olcekByKod = binaOlcekleri(taslaklar)

console.log(`${'Kod'.padEnd(6)}Ölçek`)
console.log('-'.repeat(20))
taslaklar.forEach((t) => console.log(`${t.kod.padEnd(6)}${olcekByKod[t.kod].toFixed(3)}x${t.gercek ? '  (OpenStreetMap şekli: gerçek ölçek)' : ''}`))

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

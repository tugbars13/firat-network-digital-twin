// Saf geometri yardımcıları: lon/lat -> yerel metre, pencere/çatı/ağaç yerleşimi.
// Üç.js'e özgü hiçbir şey burada yok; bu yüzden test edip anlaması kolay.
import { enlemBoylamMetre } from '../../alan/geo.js'

// GeoJSON halkası (kapalı, son nokta ilkiyle aynı) -> [[dogu, kuzey], ...] (açık, kapanış tekrarı atılmış)
export function halkaYerelMetre(halkaLonLat, merkez) {
  const pts = halkaLonLat.map(([lon, lat]) => enlemBoylamMetre(lat, lon, merkez))
  if (pts.length > 1) {
    const [x0, y0] = pts[0], [xn, yn] = pts[pts.length - 1]
    if (Math.abs(x0 - xn) < 1e-6 && Math.abs(y0 - yn) < 1e-6) pts.pop()
  }
  return pts
}

export function agirlikMerkezi(noktalar) {
  const n = noktalar.length
  const cx = noktalar.reduce((s, p) => s + p[0], 0) / n
  const cy = noktalar.reduce((s, p) => s + p[1], 0) / n
  return [cx, cy]
}

export function sinirKutusu(noktalar) {
  const xs = noktalar.map((p) => p[0]), ys = noktalar.map((p) => p[1])
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) }
}

// Bina koduna sabit (rastgele olmayan) bir sayı üretir — her açılışta aynı sonucu verir
export function kodHash(kod) {
  let h = 0
  for (const c of kod) h = (h * 31 + c.charCodeAt(0)) >>> 0
  return h
}

// Poligonun (dogu,kuzey düzleminde, CCW varsayılarak) kenarları boyunca, her katta bir sıra
// pencere konumu üretir. Dönüş: [{ pos:[x,y,z], rotY }], y=dunya yuksekligi, z=-kuzey.
export function kenarPencereleri(halkaYerel, katSayisi, katYuksekligi = 3.5, disaCikinti = 0.14) {
  const sonuc = []
  const n = halkaYerel.length
  for (let i = 0; i < n; i++) {
    const [x0, y0] = halkaYerel[i]
    const [x1, y1] = halkaYerel[(i + 1) % n]
    const dx = x1 - x0, dy = y1 - y0
    const uzunluk = Math.hypot(dx, dy)
    if (uzunluk < 5) continue // çok kısa kenarlara (çentik köşeleri) pencere koyma
    const ndx = dx / uzunluk, ndy = dy / uzunluk
    // CCW poligon için dışa dönük normal: (dy,-dx) yönü
    const nx = ndy, ny = -ndx
    const pitch = 2.8
    const kenarPay = 1.6
    const kullanimBoyu = Math.max(0, uzunluk - 2 * kenarPay)
    const adet = Math.max(1, Math.floor(kullanimBoyu / pitch))
    // dünya düzleminde dışa dönük normal (x=doğu, z=-kuzey)
    const rotY = Math.atan2(nx, -ny)
    for (let k = 0; k < adet; k++) {
      const t = kenarPay + (k + 0.5) * (kullanimBoyu / adet)
      const px = x0 + ndx * t + nx * disaCikinti
      const py = y0 + ndy * t + ny * disaCikinti
      for (let kat = 0; kat < katSayisi; kat++) {
        sonuc.push({ pos: [px, (kat + 0.52) * katYuksekligi, -py], rotY })
      }
    }
  }
  return sonuc
}

// Basit, tutarlı bir sözde-rastgele sayı üreteci (Math.random yerine; tohumla tekrar üretilebilir)
export function sozdeRastgele(tohum) {
  let s = tohum >>> 0
  return () => {
    s = (s * 1664525 + 1013904223) >>> 0
    return s / 4294967296
  }
}

// Kampüs sınırları içine, bina/yol gibi dışlama bölgelerinden kaçınarak ağaç konumu üretir
export function agacYerlesimi({ minX, maxX, minY, maxY }, disla, adet, tohum) {
  const rnd = sozdeRastgele(tohum)
  const noktalar = []
  let deneme = 0
  while (noktalar.length < adet && deneme < adet * 25) {
    deneme++
    const x = minX + rnd() * (maxX - minX)
    const y = minY + rnd() * (maxY - minY)
    const serbest = disla.every((d) => Math.hypot(x - d.x, y - d.y) > d.r)
    if (serbest) noktalar.push({ x, y: y, olcek: 0.75 + rnd() * 0.7, donus: rnd() * Math.PI * 2 })
  }
  return noktalar
}

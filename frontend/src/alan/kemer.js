// 3B ışık kemerlerinin geometrisi (ADR-042). Saf: three.js yok; dünya koordinatı [x doğu, y yukarı, z güney], metre.
// Kemer MANTIKSAL bağlantıyı gösterir (hangi bina hangisine bağlı); kablonun geçtiği yol alan/kablo_yolu.js'tedir.
import { KEMER } from './kablo_renkleri.js'

/**
 * İki çatı arasında ikinci dereceden Bezier yay. Tepe yüksekliği mesafeyle orantılıdır (KEMER.yukselme); yan: aynı iki bina
 * arasındaki kaçıncı hat (0, 1, …), her biri biraz daha yana açılır. Yan yön hattın yazılış yönüne bağlı değildir.
 * Örnek: kemerNoktalari([0,10,0], [100,10,0], 0, 2) → [[0,10,0], [50,34,0], [100,10,0]]
 */
export function kemerNoktalari(p1, p2, yan = 0, adet = 48) {
  const [dx, dz] = [p2[0] - p1[0], p2[2] - p1[2]], mesafe = Math.hypot(dx, dz) || 1
  const yon = dx > 0 || (dx === 0 && dz > 0) ? 1 : -1
  const kay = 2 * yan * KEMER.yanaAcilma * yon                    // kontrol noktasının yarısı kadarı eğriye yansır: ×2
  const orta = [
    (p1[0] + p2[0]) / 2 - dz * kay,
    (p1[1] + p2[1]) / 2 + 2 * KEMER.yukselme * mesafe,
    (p1[2] + p2[2]) / 2 + dx * kay,
  ]
  return Array.from({ length: adet + 1 }, (_, i) => {
    const t = i / adet, u = 1 - t
    return [0, 1, 2].map((e) => u * u * p1[e] + 2 * u * t * orta[e] + t * t * p2[e])
  })
}

/** Hatların kemerleri. hatlar: [{hat, durum}]; catilar: {bina: [x, y, z]}. Çatısı bilinmeyen hat çizilmez. */
export function kemerler(hatlar, catilar) {
  const sayac = {}
  return hatlar.flatMap(({ hat, durum }) => {
    const [p1, p2] = [catilar[hat.a], catilar[hat.b]]
    if (!p1 || !p2) return []
    const cift = [hat.a, hat.b].sort().join('|')
    const yan = sayac[cift] ?? 0
    sayac[cift] = yan + 1
    return [{ hat, durum, yan, noktalar: kemerNoktalari(p1, p2, yan) }]
  })
}

/**
 * Çizgiyi kameraya dönük şeride çeviren köşe verisi: her nokta iki kez (iki kenar), yön ve baştan uzaklıkla birlikte.
 * Kalınlığı ekran kartı verir (Kemerler3B.jsx), bu yüzden kamera dönünce geometri yeniden kurulmaz.
 */
export function seritVerisi(noktalar) {
  const n = noktalar.length
  const konum = new Float32Array(n * 6), yon = new Float32Array(n * 6), kenar = new Float32Array(n * 2), uzaklik = new Float32Array(n * 2)
  const sira = []
  let boy = 0
  noktalar.forEach((p, i) => {
    const a = noktalar[Math.max(0, i - 1)], b = noktalar[Math.min(n - 1, i + 1)]
    if (i) boy += Math.hypot(...p.map((v, e) => v - noktalar[i - 1][e]))
    for (const k of [0, 1]) {
      konum.set(p, (i * 2 + k) * 3)
      yon.set(b.map((v, e) => v - a[e]), (i * 2 + k) * 3)
      kenar[i * 2 + k] = k ? 1 : -1
      uzaklik[i * 2 + k] = boy
    }
    if (i) { const s = i * 2; sira.push(s - 2, s - 1, s, s - 1, s + 1, s) }
  })
  return { konum, yon, kenar, uzaklik, sira, boy }
}

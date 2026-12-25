// Binalar arası kabloların haritadaki yolu ve görünümü (ADR-041). Saf: React, Leaflet, three.js yok. Bütün geometri
// yerel metredir: [doğu, kuzey]. 2B bunu her zaman, 3B yalnız "Fiziksel güzergahı göster" açıkken çizer (ADR-042).

const uzunluk = (a, b) => Math.hypot(b[0] - a[0], b[1] - a[1])
const anahtar = (p) => `${p[0].toFixed(1)},${p[1].toFixed(1)}`
const parcaAnahtari = (a, b) => [anahtar(a), anahtar(b)].sort().join('|')

export const YEDEK_KAYMA_M = 6      // yedek hat birincilin yanından çizilir (gerçek konum değil, okunurluk)

/**
 * Hattın yolu: güzergâhı varsa (ADR-040) yol ağını izler, yoksa iki bina arası düz çizgi (Fırat örnek kampüsü).
 * metre: ([boylam, enlem]) → [doğu, kuzey]; binaYeri: {kod: [enlem, boylam]}. Ucu bilinmeyen hat null.
 */
export function hatYolu(hat, binaYeri, metre) {
  if (hat.guzergah?.length >= 2) return hat.guzergah.map(metre)
  const uc = [binaYeri[hat.a], binaYeri[hat.b]]
  return uc.every(Boolean) ? uc.map(([enlem, boylam]) => metre([boylam, enlem])) : null
}

/**
 * Hattın görünüm durumu. Hesap yok: arıza sonucu backend'dendir (/senaryo).
 *   'kopuk'  : kullanıcı kopardı ya da ucundaki cihaz arızalı / çekirdeğe ulaşamıyor
 *   'parlak' : simülasyonda trafiği taşıyan yedek hat
 *   'secili' : seçili binanın hattı ya da seçili hat (kablo türü rengini alır)
 *   'sonuk'  : dikkat başka hatlardayken geri planda kalan hat
 */
export function hatDurumu(hat, { kopan = [], arizali = [], kopanCihazlar = [], yedekHatlar = [], simAktif = false, secili = null, seciliHat = null }) {
  const ucKopuk = [hat.kaynak, hat.hedef].some((c) => arizali.includes(c) || kopanCihazlar.includes(c))
  if (kopan.includes(hat.kod) || ucKopuk) return 'kopuk'
  if (yedekHatlar.includes(hat.kod)) return 'parlak'
  if (seciliHat === hat.kod || (secili && (hat.a === secili || hat.b === secili))) return 'secili'
  return simAktif || secili ? 'sonuk' : 'normal'
}

/** Çizgiyi yana kaydırır (metre; köşelerde iki kenarın ortak normali, sivri köşede sınırlı). */
export function yanaKaydir(yol, m) {
  if (!m) return yol
  const normal = (a, b) => { const l = uzunluk(a, b) || 1; return [-(b[1] - a[1]) / l, (b[0] - a[0]) / l] }
  return yol.map((p, i) => {
    const n1 = normal(yol[Math.max(0, i - 1)], yol[Math.max(1, i)])
    const n2 = i < yol.length - 1 ? normal(p, yol[i + 1]) : n1
    const [x, y] = [n1[0] + n2[0], n1[1] + n2[1]], l = Math.hypot(x, y)
    if (l < 0.2) return [p[0] + n1[0] * m, p[1] + n1[1] * m]
    const k = m * Math.min(2 / l, 2)
    return [p[0] + (x / l) * k, p[1] + (y / l) * k]
  })
}

const DURUM_SIRASI = { sonuk: 0, normal: 1, secili: 2, kopuk: 3, parlak: 4 }

/**
 * Çizilecek çizgiler. Aynı yolu paylaşan hatlar üst üste binmesin diye aynı durum ve roldeki hatların ortak yol parçası
 * BİR kez çizilir (kesikli çizgiler üst üste binince düz görünürdü). Ortak parçayı hızlı (kalın) hat alır.
 * Girdi: [{hat, yol, durum}]. Çıktı, alttan üste: [{anahtar, hat, durum, yol}]; yedek hatların yolu yana kaymış.
 */
export function cizgiler(hatlar) {
  const cizilen = new Map()
  const sonuc = []
  const sirali = [...hatlar].sort((x, y) => DURUM_SIRASI[x.durum] - DURUM_SIRASI[y.durum]
    || Number(y.hat.yedek) - Number(x.hat.yedek) || y.hat.hiz_gbps - x.hat.hiz_gbps || (x.hat.kod < y.hat.kod ? -1 : 1))
  for (const { hat, yol, durum } of sirali) {
    const grup = `${durum}:${hat.yedek}`
    if (!cizilen.has(grup)) cizilen.set(grup, new Set())
    const var_ = cizilen.get(grup)
    let parca = null
    const bitir = () => {
      if (parca) {
        // Kaydırma yönü hattın yazılış yönüne bağlı kalmasın: parça hep batıdan doğuya
        const p = parca[0][0] <= parca[parca.length - 1][0] ? parca : [...parca].reverse()
        sonuc.push({ anahtar: `${hat.kod}:${sonuc.length}`, hat, durum, yol: hat.yedek ? yanaKaydir(p, YEDEK_KAYMA_M) : p })
      }
      parca = null
    }
    for (let i = 1; i < yol.length; i++) {
      const [a, b] = [yol[i - 1], yol[i]]
      const k = parcaAnahtari(a, b)
      if (uzunluk(a, b) < 0.05) continue
      if (var_.has(k)) { bitir(); continue }
      var_.add(k)
      parca ? parca.push(b) : (parca = [a, b])
    }
    bitir()
  }
  return sonuc
}

// Dünya yarıçapı ve haversine backend ile aynı (alan/geo.py): ortak uzunluk kural 18'in yazdığı metreyle birebir tutsun
const DUNYA_YARICAPI_M = 6371000
const RAD = Math.PI / 180
function noktaMesafesi([lo1, la1], [lo2, la2]) {
  const h = Math.sin(((la2 - la1) * RAD) / 2) ** 2 + Math.cos(la1 * RAD) * Math.cos(la2 * RAD) * Math.sin(((lo2 - lo1) * RAD) / 2) ** 2
  return 2 * DUNYA_YARICAPI_M * Math.asin(Math.sqrt(h))
}

/**
 * Ortak kanal: birincil ve yedek hattın birlikte geçtiği yol parçaları (backend kural 18 `ortak-guzergah` ile aynı grup ve
 * aynı hesap; e2e testi iki sonucu karşılaştırır). Grup: binanın iki bina hattı ya da bir dağıtım switch'inin iki çekirdek
 * hattı. Binadan yola iniş (ilk ve son parça) sayılmaz. hatlar: [{hat, yol}] (yol, hat.guzergah'ın metre hâli).
 * Çıktı: [{anahtar, metre, parcalar: [yol, …]}]; parcalar kesintisiz ortak bölümler.
 */
export function ortakKanallar(hatlar) {
  const gruplar = {}
  hatlar.forEach((h) => {
    if (!h.hat.guzergah || !['BUILDING_UPLINK', 'DIST_CORE'].includes(h.hat.tur)) return
    const anahtar = h.hat.tur === 'DIST_CORE' ? h.hat.kaynak : h.hat.a
    ;(gruplar[`${h.hat.tur}|${anahtar}`] ??= { anahtar })[h.hat.yedek ? 'yedek' : 'birincil'] = h
  })
  const k = (p) => p.join()
  const cift = (a, b) => [k(a), k(b)].sort().join('|')
  return Object.values(gruplar).flatMap(({ anahtar, birincil, yedek }) => {
    if (!birincil || !yedek) return []
    const g2 = yedek.hat.guzergah.slice(1, -1)
    const yedekte = new Set(g2.slice(1).map((p, i) => cift(g2[i], p)))
    const g = birincil.hat.guzergah
    let metre = 0, parca = null
    const parcalar = [], sayilan = new Set()
    for (let i = 2; i < g.length - 1; i++) {
      const c = cift(g[i - 1], g[i])
      if (k(g[i - 1]) === k(g[i]) || sayilan.has(c)) continue
      if (!yedekte.has(c)) { parca = null; continue }
      sayilan.add(c)
      metre += noktaMesafesi(g[i - 1], g[i])
      if (!parca) parcalar.push(parca = [birincil.yol[i - 1]])
      parca.push(birincil.yol[i])
    }
    return parcalar.length && Math.round(metre) > 0 ? [{ anahtar, metre: Math.round(metre), parcalar }] : []
  })
}

/**
 * Rögarlar: kablo yollarının ayrıldığı kavşaklar (en az üç kablo parçasının birleştiği nokta). Bina merkezleri (yolun iki
 * ucu) sayılmaz; birbirine `enAz` metreden yakın olanlar tek rögardır. Konumlar yol çizgisinden türetilir, gerçek değildir.
 */
export function rogarlar(yollar, enAz = 12) {
  const komsu = new Map()
  const uclar = new Set(yollar.flatMap((y) => [anahtar(y[0]), anahtar(y[y.length - 1])]))
  const ekle = (a, b) => {
    const k = anahtar(a)
    if (!komsu.has(k)) komsu.set(k, { p: a, kume: new Set() })
    komsu.get(k).kume.add(anahtar(b))
  }
  yollar.forEach((y) => { for (let i = 1; i < y.length; i++) if (anahtar(y[i]) !== anahtar(y[i - 1])) { ekle(y[i - 1], y[i]); ekle(y[i], y[i - 1]) } })
  const sonuc = []
  for (const [k, { p, kume }] of komsu) {
    if (kume.size >= 3 && !uclar.has(k) && sonuc.every((q) => uzunluk(p, q) >= enAz)) sonuc.push(p)
  }
  return sonuc
}

/** Uzun parçaları en çok `enCok` metrelik parçalara böler; çizginin şekli değişmez. */
export function sikla(yol, enCok) {
  return yol.flatMap((b, i) => {
    if (!i) return [b]
    const a = yol[i - 1], n = Math.max(1, Math.ceil(uzunluk(a, b) / enCok))
    return Array.from({ length: n }, (_, j) => (j === n - 1 ? b : [0, 1].map((e) => a[e] + ((b[e] - a[e]) * (j + 1)) / n)))
  })
}

/** Yol üzerinde baştan `m` metre ilerideki nokta (sona gelince sonda kalır). kum: birikimliUzunluk(yol). */
export function yolNoktasi(yol, kum, m) {
  let i = 1
  while (i < yol.length - 1 && kum[i] < m) i++
  const t = Math.min(1, Math.max(0, (m - kum[i - 1]) / (kum[i] - kum[i - 1] || 1)))
  return [0, 1].map((e) => yol[i - 1][e] + t * (yol[i][e] - yol[i - 1][e]))
}
export function birikimliUzunluk(yol) {
  const kum = [0]
  for (let i = 1; i < yol.length; i++) kum.push(kum[i - 1] + uzunluk(yol[i - 1], yol[i]))
  return kum
}

/**
 * Seçili binanın içi, ŞEMATİK: switch'ler bina merkezinin çevresinde küçük bir halkada, her switch'in AP'leri onun dışında
 * bir yayda. Gerçek yerleri bilinmez (sentetik ağ); amaç hangi kablonun neyi bağladığını göstermek.
 * Girdi: bina kodu, bütün cihazlar ve bağlantılar, merkez ([doğu, kuzey]), yaricap (m).
 * Çıktı: { dugumler: [{kod, tur, kat, x, y}], kablolar: [{kod, a, b, kablo_turu}] } (a, b: düğüm)
 */
export function binaIciSema(bina, cihazlar, baglantilar, merkez, yaricap) {
  const icerdeki = cihazlar.filter((c) => c.bina === bina)
  const switchler = icerdeki.filter((c) => c.tur !== 'AP').sort((a, b) => (a.kod < b.kod ? -1 : 1))
  const kodlar = new Set(icerdeki.map((c) => c.kod))
  const icHatlar = baglantilar.filter((l) => kodlar.has(l.kaynak) && kodlar.has(l.hedef))
  const sahip = {}
  icHatlar.forEach((l) => { sahip[l.kaynak] ??= l.hedef })          // AP_ACCESS: kaynak AP, hedef switch
  const yer = {}
  const koy = (c, aci, r) => { yer[c.kod] = { kod: c.kod, tur: c.tur, kat: c.kat ?? 1, x: merkez[0] + Math.cos(aci) * r, y: merkez[1] + Math.sin(aci) * r } }
  const dilim = (2 * Math.PI) / Math.max(1, switchler.length)
  switchler.forEach((s, i) => {
    koy(s, i * dilim, switchler.length === 1 ? 0 : yaricap * 0.5)
    const aplar = icerdeki.filter((c) => c.tur === 'AP' && sahip[c.kod] === s.kod)
    aplar.forEach((c, j) => koy(c, i * dilim + ((j + 0.5) / aplar.length - 0.5) * dilim * 0.9, yaricap))
  })
  return {
    dugumler: Object.values(yer),
    kablolar: icHatlar.filter((l) => yer[l.kaynak] && yer[l.hedef])
      .map((l) => ({ kod: l.kod, kablo_turu: l.kablo_turu, a: yer[l.kaynak], b: yer[l.hedef] })),
  }
}

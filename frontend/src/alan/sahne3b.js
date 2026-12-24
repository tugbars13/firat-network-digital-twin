// 3B sahnesinin saf kararları: hangi bina ne kadar büyütülür, hangi çatıyı alır, hangi etiket görünür,
// bir nokta kampüs sınırının içinde mi. React ve Three.js importu yok; Vitest ile ve bina çakışma testinde
// (scripts/bina_cakisma_testi.mjs) aynen kullanılır. Böylece testteki algoritma sahnedekinin kopyası olmaz.
//
// Koordinatlar: [doğu_m, kuzey_m] (veri merkezine göre yerel metre; ekranlar/Sahne3B/geo3d.js: halkaYerelMetre).

// Temsilî (tür şablonu) binalar okunabilirlik için en çok bu kadar büyütülür; iki bina arasında en az MIN_BOSLUK_M
// kalmalıdır. Değerler P1 öncesinden (tasarım tercihi; ölçüm değil).
export const HEDEF_OLCEK = 1.6
export const MIN_BOSLUK_M = 8
// Temsilî şablon gerçek boyutta bile komşusuna 8 m'den yakınsa bu orana kadar KÜÇÜLTÜLÜR (14 Aralık). Neden olur?
// Şablonun boyutu tür ortalamasından uydurulmuştur (gerçek taban izi değil); küçültmek yanlış bilgi vermez, üst üste
// binen iki bina (Fırat'ta MUH–AKM, IIBF–SUR) ise sahnede tek kütle gibi görünüyordu. Gerçek şekil asla küçülmez.
export const EN_KUCUK_OLCEK = 0.4

/**
 * Şekil gerçek mi? OpenStreetMap'ten ya da Overture'dan (OSM + Microsoft ML Buildings …; ADR-035) gelen şekil binanın
 * gerçek taban izidir; büyütülürse yanlış bilgi verir (danışmanın itirazı tam da şekillerin gerçeğe uymamasıydı).
 * Karar kampüse göre değil, şeklin kaynağına göre: backend gerçek şekle properties.gercek = true yazar; eski OSM
 * aktarımında bu alan yok, kaynak adı yeter.
 */
export function gercekSekilMi(sekil) {
  const p = sekil?.properties
  return p?.gercek === true || p?.kaynak === 'OpenStreetMap'
}

export function sinirKutusu(noktalar) {
  const xs = noktalar.map((p) => p[0]), ys = noktalar.map((p) => p[1])
  return { minX: Math.min(...xs), maxX: Math.max(...xs), minY: Math.min(...ys), maxY: Math.max(...ys) }
}

// İki eksen hizalı dikdörtgenin en kısa kenar-kenar mesafesi (iç içe ya da çakışıyorsa 0)
function dikdortgenMesafe(a, b) {
  const dx = Math.max(0, Math.max(a.minX - b.maxX, b.minX - a.maxX))
  const dy = Math.max(0, Math.max(a.minY - b.maxY, b.minY - a.maxY))
  return Math.hypot(dx, dy)
}

function olcekliSinir(disYerel, ankE, ankN, s) {
  return sinirKutusu(disYerel.map(([x, y]) => [ankE + (x - ankE) * s, ankN + (y - ankN) * s]))
}

/** t1 ile t2'nin bütün parçaları arasındaki en kısa mesafe; t1 s1, t2 s2 ölçeğinde (kendi çapası etrafında). */
export function ikiBinaMesafe(t1, t2, s1, s2 = s1) {
  let enKisa = Infinity
  for (const pA of t1.parcalarHam) {
    const rA = olcekliSinir(pA.disYerel, t1.ankE, t1.ankN, s1)
    for (const pB of t2.parcalarHam) {
      const d = dikdortgenMesafe(rA, olcekliSinir(pB.disYerel, t2.ankE, t2.ankN, s2))
      if (d < enKisa) enKisa = d
    }
  }
  return enKisa
}

/**
 * Bina başına görsel ölçek. Girdi: [{kod, ankE, ankN, gercek, parcalarHam: [{disYerel}]}]. Çıktı: {kod: ölçek}.
 * - Gerçek (OSM) şekil: her zaman 1.0 (gerçek ölçek).
 * - Temsilî şekil: HEDEF_OLCEK'e kadar; her komşuyla en az MIN_BOSLUK_M kalacak en büyük ölçek ikili aramayla.
 *   Komşuyu da aynı ölçekte varsayar (P1'den beri aynı hesap). Komşu gerçek şekilse aslında 1.0'da kalır, yani
 *   gerçek boşluk daha büyüktür: hesap güvenli tarafta kalır ve temsilî binaların ölçeği eskisiyle aynı olur.
 * Gerçek boyutta bile 8 m'den yakın temsilî bina EN_KUCUK_OLCEK'e kadar küçültülür (şablon boyutu uydurmadır).
 * Gerçek şekil asla küçülmez; o hâlde gerçek komşuyla aradaki boşluğu yalnız temsilî taraf açar.
 */
export function binaOlcekleri(taslaklar, { hedef = HEDEF_OLCEK, minBosluk = MIN_BOSLUK_M, enKucuk = EN_KUCUK_OLCEK } = {}) {
  const olcek = {}
  taslaklar.forEach((t1) => {
    if (t1.gercek) { olcek[t1.kod] = 1.0; return }
    let guvenli = hedef
    taslaklar.forEach((t2) => {
      if (t1 === t2) return
      const s2 = (s) => (t2.gercek ? 1.0 : s)          // gerçek komşu kendi ölçeğinde (1.0) kalır
      if (ikiBinaMesafe(t1, t2, guvenli, s2(guvenli)) >= minBosluk) return
      let lo = 1.0, hi = guvenli
      if (ikiBinaMesafe(t1, t2, 1.0, s2(1.0)) < minBosluk) {
        // gerçek boyutta bile yakın: küçült (ikili arama enKucuk–1.0 arasında); en küçükte de yakınsa en küçük
        lo = enKucuk; hi = 1.0
        if (ikiBinaMesafe(t1, t2, enKucuk, s2(enKucuk)) < minBosluk) { guvenli = Math.min(guvenli, enKucuk); return }
      }
      for (let i = 0; i < 24; i++) {
        const orta = (lo + hi) / 2
        if (ikiBinaMesafe(t1, t2, orta, s2(orta)) >= minBosluk) lo = orta; else hi = orta
      }
      guvenli = Math.min(guvenli, lo)
    })
    olcek[t1.kod] = Math.max(enKucuk, Math.min(hedef, guvenli))
  })
  return olcek
}

/** Basit poligonun alanı (shoelace; yön önemsiz). */
export function poligonAlani(noktalar) {
  let a = 0
  for (let i = 0; i < noktalar.length; i++) {
    const [x0, y0] = noktalar[i], [x1, y1] = noktalar[(i + 1) % noktalar.length]
    a += x0 * y1 - x1 * y0
  }
  return Math.abs(a) / 2
}

/** Parçanın, eksen hizalı sınır kutusunu ne kadar doldurduğu (0–1). Temsilî şablonların kanatları 1.0'dır. */
export function kutuDolulugu(noktalar) {
  const k = sinirKutusu(noktalar)
  const kutu = (k.maxX - k.minX) * (k.maxY - k.minY)
  return kutu > 0 ? poligonAlani(noktalar) / kutu : 0
}

// Kiremit, tonoz ve parapetli düz çatı parçanın sınır kutusuna göre kurulur. Kutuyu bu orandan az dolduran
// parçada (döndürülmüş, L, ince uzun OSM şekilleri) çatı binadan taşar: B55 ve Fırat'taki TEK, KUT.
export const KUTU_CATI_ESIGI = 0.95

/**
 * Parçanın çatı cinsi. `binaCinsi` binanın türünden/şablonundan gelen istek ('kiremit' | 'tonoz' | 'duz').
 * Parça kutusunu doldurmuyorsa 'sekil' döner: çatı gerçek şeklin üstüne ince ve düz çizilir (OSM'de çatı biçimi
 * bilinmez; uydurmak yerine düz bırakılır).
 */
export function parcaCatiCinsi(disYerel, binaCinsi) {
  return kutuDolulugu(disYerel) >= KUTU_CATI_ESIGI ? binaCinsi : 'sekil'
}

/** Ad "Bina 12" gibi otomatik verilmiş değilse bina adlıdır (OSM aktarımı adsız binalara böyle ad verir). */
export function adliBinaMi(ad) {
  return Boolean(ad) && !/^Bina \d+$/.test(ad.trim())
}

// Adsız binaların etiketi kamera bu mesafeden (m) yakınsa görünür.
export const ADSIZ_ETIKET_MESAFESI_M = 450

/**
 * Hangi etiketler görünür? Etiket hep kendi binasının üstünde durur; çakışan etiket itilmez, gizlenir.
 * Girdi: [{kod, x, y (ekran px), genislik, yukseklik (px), mesafe (m), adli, vurgulu}] (ekran dışı olanlar verilmez).
 * Sıra: vurgulu (seçili ya da üzerine gelinen) her zaman görünür; sonra adlılar, sonra yakınlaşılmışsa adsızlar;
 * her grupta kameraya yakın olan önce. Önceki bir etiketle çakışan gizlenir.
 * Çıktı: görünür kodların kümesi.
 */
export function gorunurEtiketler(adaylar, { adsizMesafe = ADSIZ_ETIKET_MESAFESI_M } = {}) {
  const sira = adaylar
    .filter((e) => e.vurgulu || e.adli || e.mesafe <= adsizMesafe)
    .map((e) => ({ ...e, oncelik: e.vurgulu ? 0 : e.adli ? 1 : 2 }))
    .sort((a, b) => a.oncelik - b.oncelik || a.mesafe - b.mesafe)
  const yerlesen = []
  for (const e of sira) {
    const cakisir = yerlesen.some((y) => Math.abs(e.x - y.x) < (e.genislik + y.genislik) / 2
      && Math.abs(e.y - y.y) < (e.yukseklik + y.yukseklik) / 2)
    if (!cakisir || e.vurgulu) yerlesen.push(e)
  }
  return new Set(yerlesen.map((e) => e.kod))
}

/** Nokta poligonun içinde mi (ışın yöntemi). Ağaçları kampüs sınırının içine koymak için. */
export function noktaIcinde([x, y], halka) {
  let ic = false
  for (let i = 0, j = halka.length - 1; i < halka.length; j = i++) {
    const [xi, yi] = halka[i], [xj, yj] = halka[j]
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) ic = !ic
  }
  return ic
}

/**
 * Kampüs sınırı (GeoJSON Feature: Polygon ya da MultiPolygon) → dış halkalar listesi, yerel metrede.
 * `donustur(halkaLonLat)` → [[doğu, kuzey], ...] (sahnede halkaYerelMetre). Sınır yoksa boş liste.
 */
export function sinirHalkalari(sinir, donustur) {
  const g = sinir?.geometry
  if (!g) return []
  const poligonlar = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []
  return poligonlar.filter((p) => p?.[0]?.length >= 3).map((p) => donustur(p[0]))
}

/**
 * "Tüm kampüs" kamerası: hedefe `yon` yönünden bakan kameranın, bütün `noktalar` ([x, y, z] dünya) ekranın
 * `doluluk` oranına sığacak en kısa uzaklığı (ikili arama). Eski hesap binaları bir küreyle çevreliyordu: ekranın
 * en-boy oranını ve eğik bakışı hesaba katmadığı için geniş yayılan kampüste binalar ekranın küçük bir köşesinde
 * kalıyordu. Burada noktalar gerçekten izdüşürülür (perspektif). yon birim vektör, yukarı +y.
 */
export function kameraUzakligi({ noktalar, hedef, yon, fovDerece, enBoy, doluluk = 0.9 }) {
  const ileri = yon.map((v) => -v)
  const sag = normal(capraz(ileri, [0, 1, 0]))
  const yukari = capraz(sag, ileri)
  const tanD = Math.tan((fovDerece * Math.PI) / 360), tanY = tanD * enBoy
  const sigar = (D) => noktalar.every((p) => {
    const r = [0, 1, 2].map((i) => p[i] - (hedef[i] + yon[i] * D))
    const z = nokta(r, ileri)
    if (z <= 0.1) return false
    return Math.abs(nokta(r, sag) / (z * tanY)) <= doluluk && Math.abs(nokta(r, yukari) / (z * tanD)) <= doluluk
  })
  let hi = 1
  while (!sigar(hi) && hi < 1e7) hi *= 2
  let lo = hi / 2
  for (let i = 0; i < 40; i++) { const orta = (lo + hi) / 2; if (sigar(orta)) hi = orta; else lo = orta }
  return hi
}

const nokta = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
const capraz = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const normal = (a) => { const u = Math.hypot(...a); return a.map((v) => v / u) }

/**
 * Açılış kamerasının odağı (14 Aralık): binaların YOĞUN olduğu bölge. Neden? Haritadan gelen kampüste (firat-osm)
 * sınır 2,5 km; binaların çoğu güneyde toplanmış, kuzey boş. Bütün binalara sığdırınca yoğun bölge küçük kalıyordu.
 * Nasıl? Her bina merkezi aday; adayın YARICAP_M çevresindeki taban alanı toplamı en büyük olan "çekirdek". Sonra
 * binalar çekirdeğe uzaklık sırasıyla eklenir, toplam taban alanının `oran`ına ulaşınca durulur.
 * Girdi: [{kod, x, z, alan}] (yerel metre; alan m²). Çıktı: {merkez: [x, z], kodlar: [...]} ya da boş girdide null.
 * Örnek: üç bina kümede, biri 2 km uzakta (küçük) → odak kümenin ortası, uzak bina dışarıda.
 */
export const ODAK_YARICAP_M = 250
export function yogunOdak(binalar, { oran = 0.8, yaricap = ODAK_YARICAP_M } = {}) {
  if (!binalar.length) return null
  const toplam = binalar.reduce((s, b) => s + b.alan, 0)
  let cekirdek = binalar[0], enCok = -1
  for (const a of binalar) {
    let s = 0
    for (const b of binalar) if (Math.hypot(a.x - b.x, a.z - b.z) <= yaricap) s += b.alan
    if (s > enCok) { enCok = s; cekirdek = a }
  }
  const sirali = [...binalar].sort((a, b) => Math.hypot(a.x - cekirdek.x, a.z - cekirdek.z)
    - Math.hypot(b.x - cekirdek.x, b.z - cekirdek.z) || (a.kod < b.kod ? -1 : 1))
  const secilen = []
  let birikim = 0
  for (const b of sirali) {
    secilen.push(b)
    birikim += b.alan
    if (birikim >= toplam * oran) break
  }
  const agirlik = secilen.reduce((s, b) => s + b.alan, 0) || 1
  return {
    merkez: [secilen.reduce((s, b) => s + b.x * b.alan, 0) / agirlik, secilen.reduce((s, b) => s + b.z * b.alan, 0) / agirlik],
    kodlar: secilen.map((b) => b.kod),
  }
}

// Kenar çizgisinde köşe dikmesi bu açıdan (derece) fazla dönen köşelere konur (Sahne3B/Kenarlar.jsx).
export const KOSE_ESIGI_DERECE = 20
/** b noktası, a→b→c yolunda gerçek bir köşe mi (yön değişimi eşikten büyük)? Aynı noktalar köşe sayılmaz. */
export function koseMi(a, b, c, esik = KOSE_ESIGI_DERECE) {
  const [ux, uy] = [b[0] - a[0], b[1] - a[1]], [vx, vy] = [c[0] - b[0], c[1] - b[1]]
  const lu = Math.hypot(ux, uy), lv = Math.hypot(vx, vy)
  if (!lu || !lv) return false
  const cos = Math.max(-1, Math.min(1, (ux * vx + uy * vy) / (lu * lv)))
  return (Math.acos(cos) * 180) / Math.PI > esik
}

// Çatı rengi bina TÜRÜNE göre (14 Aralık, Tuğba): Fakülte, Rektörlük ve Yurt kiremit, diğerleri gri. GÖRSEL TERCİHTİR:
// OSM/Overture'da çatı rengi yok; kampüse göre değil türe göre verilir ki Fırat ve firat-osm aynı kurala uysun.
// Çatının BİÇİMİ (kırma, tonoz, düz) ayrı karardır (şablon ve parça şekli); bu yalnız rengi seçer.
export const KIREMIT_TURLERI = new Set(['Fakülte', 'Rektörlük', 'Yurt'])
/** 'kiremit' | 'gri'. Örnek: catiRengiCinsi('Fakülte') → 'kiremit'; catiRengiCinsi('Belirsiz') → 'gri' */
export function catiRengiCinsi(tur) {
  return KIREMIT_TURLERI.has(tur) ? 'kiremit' : 'gri'
}

/**
 * 3B hattın kavisi (Hat.jsx çizer): iki çatı noktası arasında ikinci derece Bezier; orta kontrol noktası, mesafeyle
 * orantılı yükseklikte (en çok 110 m) binaların üstüne kalkar. Saf: three.js yok, Vitest ile sınanır.
 * tepe: kavisin t = 0,5 noktası (= p1/4 + orta/2 + p2/4). Test kancası (Sahne3B: hatEkranKonumlari) hattın ekrandaki yerini
 * buradan bulur: Playwright tuvalde hatta tıklayabilsin.
 * Örnek: hatKavisi([0,10,0], [100,10,0]) → { orta: [50, 44, 0], tepe: [50, 27, 0] }
 */
export function hatKavisi(p1, p2) {
  const uzaklik = Math.hypot(p2[0] - p1[0], p2[2] - p1[2])
  const yukselme = Math.min(110, 20 + uzaklik * 0.14)
  const orta = [(p1[0] + p2[0]) / 2, Math.max(p1[1], p2[1]) + yukselme, (p1[2] + p2[2]) / 2]
  const tepe = orta.map((o, i) => p1[i] / 4 + o / 2 + p2[i] / 4)
  return { orta, tepe }
}

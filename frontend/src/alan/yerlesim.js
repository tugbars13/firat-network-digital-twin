// Mantıksal topoloji ekranının yerleşimi (ADR-027, K2 a: elle, deterministik). Saf JS: React ve React Flow yok;
// çıktı React Flow'un anladığı düz nesnelerdir ({nodes, edges}), ekran yalnız çizer.
//
// Yerleşim üç katman (ağ tasarımındaki hiyerarşik model: çekirdek / dağıtım / erişim):
//   1. satır : çekirdek switch'leri, ortada
//   2. satır : dağıtım switch'leri, kendi bölgelerinin sütununun üstünde
//   3. satır : bina grupları; her bölge bir sütun, sütunlar batıdan doğuya (ortalama boylam, haritayla aynı yön)
// Bina grubu kapalıyken (varsayılan, K7) tek düğümdür: içindeki hatlar gizlenir, dışarı giden hatlar gruba bağlanır.
// Açık grupta switch'ler kod sırasıyla alt alta (Fırat'ta bu halka sırasıdır: AS01–AS02–…–AS10–AS01; komşu
// switch'ler komşu satırda, yalnız halkayı kapatan hat soldan dolanır; kat bilgisi düğümün üstünde yazar).
// Her switch'in AP'leri yanında "n AP" sayacında, tıklayınca açılır.
//
// Neden elle? Aynı veri her zaman aynı resmi verir (jüriye anlatması ve test etmesi kolay); bağımlılık yok.
// Bedeli: kablo çakışmalarını en aza indirmez (dagre/elk bunu yapar; gerekirse grup içi için elk, ADR-027).
import { kapsamdaMi } from './ag_kapsami.js'

export const OLCU = {
  cihaz: { g: 172, y: 52 },
  ap: { g: 124, y: 34 },
  grupKapali: { g: 216, y: 84 },
  grupBaslik: 44, grupIc: 16, satirArasi: 22, apArasi: 8, apSutun: 4, apYanBosluk: 44,
  sutunArasi: 80, grupArasi: 28, cekirdekArasi: 240, dagitimArasi: 210,
  y: { cekirdek: 0, dagitim: 190, gruplar: 400 },
}

const KATMAN_DISI = new Set(['CORE', 'DISTRIBUTION'])   // bina grubuna girmeyen, kendi satırında duran cihazlar
const ortalama = (xs) => (xs.length ? xs.reduce((s, x) => s + x, 0) / xs.length : 0)
const grupId = (bina) => `grup:${bina}`
const sayacId = (anahtar) => `ap:${anahtar}`
const kodSirasi = (a, b) => (a < b ? -1 : a > b ? 1 : 0)

/** AP → bağlı olduğu switch (AP_ACCESS hatlarından; uçlardan hangisi AP ise). */
function apSahipleri(cihazTuru, baglantilar) {
  const sahip = {}
  baglantilar.forEach((l) => {
    if (cihazTuru[l.kaynak] === 'AP' && cihazTuru[l.hedef] !== 'AP') sahip[l.kaynak] = l.hedef
    else if (cihazTuru[l.hedef] === 'AP' && cihazTuru[l.kaynak] !== 'AP') sahip[l.hedef] = l.kaynak
  })
  return sahip
}

/** Bina grubunun içini (açık hâli) ve boyutunu hesaplar. Konumlar grubun sol üst köşesine göredir. */
function grupIci(bina, uyeler, apSahibi, acikAp) {
  const { cihaz, ap, grupBaslik, grupIc, satirArasi, apArasi, apSutun, apYanBosluk } = OLCU
  // Kat sırası denendi (7 Aralık): Fırat'ta katlar halkada sıralı değil (AS01 ve AS06 kat 1), halkanın hemen her
  // hattı soldan dolanıyordu. Kod sırası mantıksal görünüm için daha okunaklı.
  const switchler = uyeler.filter((d) => d.tur !== 'AP').sort((a, b) => kodSirasi(a.kod, b.kod))
  const apListesi = {}                                    // switch kodu (ya da "sahipsiz") → AP'ler
  uyeler.filter((d) => d.tur === 'AP').forEach((d) => {
    const s = switchler.some((x) => x.kod === apSahibi[d.kod]) ? apSahibi[d.kod] : `${bina}:sahipsiz`
    ;(apListesi[s] ??= []).push(d)
  })
  const satirlar = switchler.map((s) => ({ sw: s, aplar: apListesi[s.kod] ?? [], anahtar: s.kod }))
  if (apListesi[`${bina}:sahipsiz`]) satirlar.push({ sw: null, aplar: apListesi[`${bina}:sahipsiz`], anahtar: `${bina}:sahipsiz` })

  const dugumler = []
  let y = grupBaslik
  let enGenis = 0
  const apX = grupIc + cihaz.g + apYanBosluk
  satirlar.forEach(({ sw, aplar, anahtar }) => {
    let yukseklik = cihaz.y
    if (sw) dugumler.push({ cihaz: sw, x: grupIc, y, g: cihaz.g, h: cihaz.y })
    let sag = grupIc + cihaz.g
    if (aplar.length) {
      aplar.sort((a, b) => kodSirasi(a.kod, b.kod))
      if (acikAp.has(anahtar)) {
        const sutun = Math.min(apSutun, aplar.length)
        aplar.forEach((d, i) => dugumler.push({
          cihaz: d, x: apX + (i % apSutun) * (ap.g + apArasi), y: y + Math.floor(i / apSutun) * (ap.y + apArasi), g: ap.g, h: ap.y,
        }))
        const satir = Math.ceil(aplar.length / apSutun)
        yukseklik = Math.max(yukseklik, satir * (ap.y + apArasi) - apArasi)
        sag = apX + sutun * (ap.g + apArasi) - apArasi
      } else {
        dugumler.push({ sayac: anahtar, aplar, x: apX, y: y + (cihaz.y - ap.y) / 2, g: ap.g, h: ap.y })
        sag = apX + ap.g
      }
    }
    enGenis = Math.max(enGenis, sag)
    y += yukseklik + satirArasi
  })
  const g = Math.max(OLCU.grupKapali.g, enGenis + grupIc)
  const h = Math.max(OLCU.grupKapali.y, (satirlar.length ? y - satirArasi : y) + grupIc)
  return { dugumler, g, h }
}

/**
 * Mantıksal görünüm.
 * Girdi: binalar, cihazlar, baglantilar (API kayıtları), secenekler:
 *   acikGruplar: Set<bina kodu>, acikAp: Set<switch kodu | "BINA:sahipsiz">, spof: Set<cihaz ya da bağlantı kodu>,
 *   asim: Set<bina kodu> (20:1 aşımı)
 * Çıktı: { nodes, edges, ozet: {gorunenCihaz, toplamCihaz, gorunenBaglanti, toplamBaglanti}, temsil }
 *   temsil: cihaz kodu → ekrandaki düğümün kimliği (kapalı grupta grup, kapalı AP'de sayaç)
 */
export function mantiksalGorunum(binalar, cihazlar, baglantilar, secenekler = {}) {
  const { acikGruplar = new Set(), acikAp = new Set(), spof = new Set(), asim = new Set() } = secenekler
  const cihazTuru = Object.fromEntries(cihazlar.map((d) => [d.kod, d.tur]))
  const apSahibi = apSahipleri(cihazTuru, baglantilar)
  const binaKaydi = Object.fromEntries(binalar.map((b) => [b.kod, b]))

  // Gruplar: ağ kapsamındaki her bina (cihazı olmayan yeni bina da boş grup olarak görünür) + kaydı olmayan bina kodları.
  // Kapsam dışı bina (ADR-035; haritadan gelen ≈300 bina) grup olarak çizilmez: ağı yoktur, cihaz da eklenemez.
  const uyeler = {}
  binalar.filter(kapsamdaMi).forEach((b) => { uyeler[b.kod] = [] })
  const katman = { CORE: [], DISTRIBUTION: [] }
  cihazlar.forEach((d) => {
    if (KATMAN_DISI.has(d.tur)) katman[d.tur].push(d)
    else (uyeler[d.bina] ??= []).push(d)
  })
  katman.CORE.sort((a, b) => kodSirasi(a.kod, b.kod))

  // Sütunlar: bölgeler, ortalama boylama göre batıdan doğuya (bölgesiz bina "Diğer")
  const bolgeOf = (kod) => binaKaydi[kod]?.bolge || 'Diğer'
  const dagitimBinasi = new Set(katman.DISTRIBUTION.map((d) => d.bina))
  const sutunlar = new Map()
  Object.keys(uyeler).forEach((kod) => {
    const b = bolgeOf(kod)
    if (!sutunlar.has(b)) sutunlar.set(b, [])
    sutunlar.get(b).push(kod)
  })
  const sutunListesi = [...sutunlar.entries()].map(([bolge, kodlar]) => ({
    bolge,
    // dağıtım switch'ini barındıran bina önce, sonra kod sırası
    kodlar: kodlar.sort((a, b) => (dagitimBinasi.has(b) - dagitimBinasi.has(a)) || kodSirasi(a, b)),
    boylam: ortalama(kodlar.map((k) => binaKaydi[k]?.boylam).filter((x) => typeof x === 'number')),
  })).sort((a, b) => a.boylam - b.boylam || kodSirasi(a.bolge, b.bolge))

  const nodes = []
  const temsil = {}
  const mutlak = {}                     // düğüm kimliği → {x, y} (kenar yönü için)
  const grupDugumleri = []
  let x = 0
  const sutunAraligi = {}
  sutunListesi.forEach((sutun) => {
    let y = OLCU.y.gruplar
    let genislik = OLCU.cihaz.g
    sutun.kodlar.forEach((bina) => {
      const liste = uyeler[bina]
      const acik = acikGruplar.has(bina)
      const ic = acik ? grupIci(bina, liste, apSahibi, acikAp) : null
      const g = ic ? ic.g : OLCU.grupKapali.g
      const h = ic ? ic.h : OLCU.grupKapali.y
      const id = grupId(bina)
      const spofSayisi = liste.filter((d) => spof.has(d.kod)).length
      grupDugumleri.push({
        id, type: 'grup', position: { x, y }, width: g, height: h,
        data: {
          bina, ad: binaKaydi[bina]?.ad ?? bina, acik, bolge: bolgeOf(bina),
          switchSayisi: liste.filter((d) => d.tur !== 'AP').length, apSayisi: liste.filter((d) => d.tur === 'AP').length,
          spofSayisi, asim: asim.has(bina), kayitsiz: !binaKaydi[bina],
        },
      })
      mutlak[id] = { x, y }
      if (ic) {
        ic.dugumler.forEach((n) => {
          const nid = n.cihaz ? n.cihaz.kod : sayacId(n.sayac)
          nodes.push(n.cihaz
            ? { id: nid, type: 'cihaz', parentId: id, extent: 'parent', position: { x: n.x, y: n.y }, width: n.g, height: n.h,
                data: { ...n.cihaz, spof: spof.has(n.cihaz.kod) } }
            : { id: nid, type: 'apSayac', parentId: id, extent: 'parent', position: { x: n.x, y: n.y }, width: n.g, height: n.h,
                data: { anahtar: n.sayac, sayi: n.aplar.length, spofSayisi: n.aplar.filter((d) => spof.has(d.kod)).length } })
          mutlak[nid] = { x: x + n.x, y: y + n.y }
          if (n.cihaz) temsil[n.cihaz.kod] = nid
          else n.aplar.forEach((d) => { temsil[d.kod] = nid })
        })
      }
      liste.forEach((d) => { temsil[d.kod] ??= id })   // kapalı grupta (ya da açık grupta gösterilmeyen) → grup
      genislik = Math.max(genislik, g)
      y += h + OLCU.grupArasi
    })
    sutunAraligi[sutun.bolge] = { x0: x, x1: x + genislik }
    x += genislik + OLCU.sutunArasi
  })
  const toplamGenislik = Math.max(0, x - OLCU.sutunArasi)

  // Dağıtım: kendi bölgesinin sütununun üstünde, ortalı; aynı sütunda birden fazlaysa yan yana
  const sutundakiDagitim = {}
  katman.DISTRIBUTION.forEach((d) => {
    const b = sutunAraligi[d.bolge] ? d.bolge : bolgeOf(d.bina)
    ;(sutundakiDagitim[b] ??= []).push(d)
  })
  const katmanDugumleri = []
  Object.entries(sutundakiDagitim).forEach(([bolge, liste]) => {
    liste.sort((a, b) => kodSirasi(a.kod, b.kod))
    const aralik = sutunAraligi[bolge] ?? { x0: 0, x1: toplamGenislik }
    const orta = (aralik.x0 + aralik.x1) / 2
    const bas = orta - ((liste.length - 1) * OLCU.dagitimArasi) / 2 - OLCU.cihaz.g / 2
    liste.forEach((d, i) => katmanDugumleri.push({ cihaz: d, x: bas + i * OLCU.dagitimArasi, y: OLCU.y.dagitim }))
  })
  // Çekirdek: bütün genişliğin ortasında
  const cekBas = toplamGenislik / 2 - ((katman.CORE.length - 1) * OLCU.cekirdekArasi) / 2 - OLCU.cihaz.g / 2
  katman.CORE.forEach((d, i) => katmanDugumleri.push({ cihaz: d, x: cekBas + i * OLCU.cekirdekArasi, y: OLCU.y.cekirdek }))
  katmanDugumleri.forEach(({ cihaz, x: cx, y: cy }) => {
    temsil[cihaz.kod] = cihaz.kod
    mutlak[cihaz.kod] = { x: cx, y: cy }
  })

  // React Flow: ebeveyn düğüm çocuklarından önce gelmeli
  const tumDugumler = [
    ...katmanDugumleri.map(({ cihaz, x: cx, y: cy }) => ({
      id: cihaz.kod, type: 'cihaz', position: { x: cx, y: cy }, width: OLCU.cihaz.g, height: OLCU.cihaz.y,
      data: { ...cihaz, spof: spof.has(cihaz.kod) },
    })),
    ...grupDugumleri,
    ...nodes,
  ]
  const turu = Object.fromEntries(tumDugumler.map((n) => [n.id, n.type]))
  const ebeveyn = Object.fromEntries(tumDugumler.filter((n) => n.parentId).map((n) => [n.id, n.parentId]))

  // Kenarlar: her bağlantı, iki ucunun ekrandaki temsilcisi arasında. İki uç aynı düğümdeyse (kapalı grubun içi)
  // gizlenir. Gerçek uçları görünmeyen hatlar (kapalı gruba giden) aynı türdekilerle birleştirilir: "×2".
  const apTemsilcisi = (l) => (l.tur !== 'AP_ACCESS' ? null
    : cihazTuru[l.kaynak] === 'AP' ? temsil[l.kaynak] : cihazTuru[l.hedef] === 'AP' ? temsil[l.hedef] : null)
  const edges = []
  const birlesik = new Map()
  let gorunenBaglanti = 0
  baglantilar.forEach((l) => {
    const a = temsil[l.kaynak]
    const b = temsil[l.hedef]
    if (!a || !b || a === b) return
    if (a === l.kaynak && b === l.hedef) {
      gorunenBaglanti += 1
      edges.push(kenar(l.kod, a, b, [l], apTemsilcisi(l), { turu, mutlak, ebeveyn, spof }))
      return
    }
    const [u, v] = a < b ? [a, b] : [b, a]
    const anahtar = `${u}|${v}|${l.yedek}|${l.kablo_turu}|${l.hiz_gbps}`
    if (!birlesik.has(anahtar)) birlesik.set(anahtar, { u, v, hatlar: [] })
    birlesik.get(anahtar).hatlar.push(l)
  })
  for (const [anahtar, { u, v, hatlar }] of birlesik) {
    edges.push(kenar(`birlesik:${anahtar}`, u, v, hatlar, apTemsilcisi(hatlar[0]), { turu, mutlak, ebeveyn, spof }))
  }

  return {
    nodes: tumDugumler,
    edges,
    temsil,
    ozet: {
      gorunenCihaz: tumDugumler.filter((n) => n.type === 'cihaz').length, toplamCihaz: cihazlar.length,
      gorunenBaglanti, toplamBaglanti: baglantilar.length,
    },
  }
}

/**
 * Bir kenar (bir ya da birleşik birkaç bağlantı). Uç seçimi:
 *  - AP hattı, AP ya da AP sayacı görünüyorsa: switch'in sağından AP'nin soluna
 *  - aynı açık grupta, alt alta olmayan iki switch (halkanın kapanan hattı): ikisinin de solundan (basamaklı çizgi)
 *  - aynı satırdaki iki düğüm (iki çekirdek arası): soldakinin sağından sağdakinin soluna
 *  - diğerleri: üstteki düğümün altından alttakinin üstüne
 * apTarafi: AP hattında AP ucunun ekrandaki temsilcisi (yoksa null).
 */
function kenar(id, a, b, hatlar, apTarafi, { turu, mutlak, ebeveyn, spof }) {
  const l = hatlar[0]
  const ustteki = mutlak[a].y <= mutlak[b].y ? a : b
  let kaynak = ustteki
  let hedef = ustteki === a ? b : a
  let uclar = ['alt-c', 'ust-g']
  let tip = 'default'
  const dy = Math.abs(mutlak[a].y - mutlak[b].y)
  if (apTarafi && (turu[apTarafi] === 'apSayac' || turu[apTarafi] === 'cihaz')) {
    hedef = apTarafi
    kaynak = apTarafi === a ? b : a
    uclar = ['sag-c', 'sol-g']
  } else if (ebeveyn[a] && ebeveyn[a] === ebeveyn[b] && dy > OLCU.cihaz.y + OLCU.satirArasi + 1) {
    uclar = ['sol-c', 'sol-g']
    tip = 'smoothstep'
  } else if (dy < 1) {
    kaynak = mutlak[a].x <= mutlak[b].x ? a : b
    hedef = kaynak === a ? b : a
    uclar = ['sag-c', 'sol-g']
  }
  return {
    id, source: kaynak, target: hedef, sourceHandle: uclar[0], targetHandle: uclar[1], type: tip,
    data: { kodlar: hatlar.map((h) => h.kod), stil: kabloStili(l, hatlar.some((h) => spof.has(h.kod))), sayi: hatlar.length },
  }
}

/**
 * Kablonun çizim anlamı (renk tasarım katmanında: tasarim/renkler.js KABLO_RENK).
 * cins: kablo türü adından ('tek-modlu' | 'cok-modlu' | 'bakir' | 'bilinmiyor'); kalinlik: hız (1G ince, 40G kalın);
 * kesikli: yedek hat; spof: tek hata noktası (kırmızı).
 */
export function kabloStili(baglanti, spof = false) {
  const ad = (baglanti.kablo_turu ?? '').toLocaleLowerCase('tr-TR')
  const cins = ad.includes('tek modlu') ? 'tek-modlu' : ad.includes('çok modlu') ? 'cok-modlu' : ad.includes('bakır') ? 'bakir' : 'bilinmiyor'
  const hiz = baglanti.hiz_gbps ?? 0
  const kalinlik = hiz >= 40 ? 4 : hiz >= 10 ? 2.5 : 1.25
  return { cins, kalinlik, kesikli: !!baglanti.yedek, spof }
}

// Kampüse özgü bilgileri VERİDEN türeten saf fonksiyonlar (React ve API importu yok).
//
// Neden? Arayüzde Fırat'a özgü sabitler vardı: veri merkezinin ve omurga binalarının kodları, bina kodlarıyla
// elle yazılmış 3B kamera kümeleri, cihaz koduyla yazılmış hazır arıza senaryoları.
// Bu proje herhangi bir kampüs için çalışmalı (CLAUDE.md, kapsam); ikinci örnek kampüs (H4) açıldığında
// bu sabitler yanlış binaları gösterirdi. Burada aynı bilgiler bina ve cihaz kayıtlarından çıkarılır.
// Kanıt: kampus_turetme.test.js, Fırat verisinde eski sabitlerle aynı sonucu verir.

export const VERI_MERKEZI_TURU = 'Veri merkezi'   // backend alan/bina_turu.py ile aynı yazım

// Omurga renkleri (3B halka ve etiket): veri merkezi mor, dağıtım binası yeşil (P1 öncesindeki renklerle aynı).
export const OMURGA_RENK = { veriMerkezi: '#4A3FBF', dagitim: '#1F7A6B' }

/** Veri merkezi binasının kodu: türü "Veri merkezi" olan ilk bina; yoksa null. */
export function veriMerkeziBinasi(binalar) {
  return binalar.find((b) => b.tur === VERI_MERKEZI_TURU)?.kod ?? null
}

/** Dağıtım switch'i barındıran binalar (veri sırasıyla, tekrarsız). Ağ karşılığı: omurganın orta katmanı. */
export function dagitimBinalari(cihazlar) {
  return [...new Set(cihazlar.filter((d) => d.tur === 'DISTRIBUTION').map((d) => d.bina))]
}

/** {bina kodu: renk}: veri merkezi + dağıtım binaları. Eskiden elle yazılan omurga bina listesinin veriden hâli. */
export function omurgaRenkleri(binalar, cihazlar) {
  const vm = veriMerkeziBinasi(binalar)
  const renkler = {}
  dagitimBinalari(cihazlar).forEach((k) => { renkler[k] = OMURGA_RENK.dagitim })
  if (vm) renkler[vm] = OMURGA_RENK.veriMerkezi
  return renkler
}

/**
 * Binalar arası (omurga) hatlar: iki ucu farklı binada olan ve iki binanın da konumu bilinen bağlantılar.
 * Her hatta a/b = uçların bina kodu. Harita ve 3B yalnız bunları çizer (bina içi kablolar Mantıksal ekranda).
 */
export function omurgaHatlari(binalar, cihazlar, baglantilar) {
  const konumlu = new Set(binalar.map((b) => b.kod))
  const cihazBina = Object.fromEntries(cihazlar.map((d) => [d.kod, d.bina]))
  return baglantilar
    .map((l) => ({ ...l, a: cihazBina[l.kaynak], b: cihazBina[l.hedef] }))
    .filter((l) => l.a && l.b && l.a !== l.b && konumlu.has(l.a) && konumlu.has(l.b))
}

const ortalama = (xs) => xs.reduce((s, x) => s + x, 0) / xs.length
const uzaklik2 = (a, b) => (a.enlem - b.enlem) ** 2 + (a.boylam - b.boylam) ** 2

/**
 * 3B kamera kümeleri: binalar `bolge` alanına göre gruplanır.
 * - Yalnız veri merkezinden oluşan bölge (Fırat'ta "Çekirdek") ayrı küme olmaz; veri merkezi en yakın
 *   binanın kümesine katılır (tek binalık bir kamera görünümü işe yaramaz).
 * - Sıra doğudan batıya (ortalama boylam büyükten küçüğe): ekranda harita yönüyle aynı sırada durur.
 * - `acilis`: veri merkezini içeren küme (eski açılış görünümüyle aynı); veri merkezi yoksa ilk küme.
 * - Hiçbir binada bölge yoksa (ör. OSM'den aktarılan kampüs) küme yoktur: ekranda yalnız "Tüm kampüs" düğmesi
 *   kalır (eskiden bütün binalar tek bir "Diğer" kümesine düşüyor ve "Tüm kampüs"ün kopyası bir düğme çıkıyordu).
 * - Ağ kapsamı dışındaki bölgesiz yapı kümeye girmez (25 Aralık): firat-osm'de 312 yapılık "Diğer" düğmesi çıkardı.
 * Dönüş: { kumeler: [{anahtar, etiket, kodlar}], acilis }
 */
export function kameraKumeleri(hepsi) {
  const binalar = hepsi.filter((b) => b.bolge || b.ag_kapsaminda !== false)
  if (!binalar.some((b) => b.bolge)) return { kumeler: [], acilis: null }
  const vm = veriMerkeziBinasi(binalar)
  const gruplar = new Map()
  binalar.forEach((b) => {
    const anahtar = b.bolge || 'Diğer'
    if (!gruplar.has(anahtar)) gruplar.set(anahtar, [])
    gruplar.get(anahtar).push(b)
  })
  // yalnız veri merkezinden oluşan bölgeyi en yakın binanın bölgesine kat
  for (const [anahtar, liste] of gruplar) {
    if (liste.length === 1 && liste[0].kod === vm && gruplar.size > 1) {
      const digerleri = binalar.filter((b) => b.kod !== vm)
      const yakin = digerleri.reduce((en, b) => (uzaklik2(b, liste[0]) < uzaklik2(en, liste[0]) ? b : en))
      gruplar.get(yakin.bolge || 'Diğer').unshift(liste[0])
      gruplar.delete(anahtar)
      break
    }
  }
  const kumeler = [...gruplar.entries()]
    .map(([anahtar, liste]) => ({ anahtar, etiket: anahtar, kodlar: liste.map((b) => b.kod),
      boylam: ortalama(liste.map((b) => b.boylam)) }))
    .sort((x, y) => y.boylam - x.boylam)
    .map(({ anahtar, etiket, kodlar }) => ({ anahtar, etiket, kodlar }))
  const acilis = kumeler.find((k) => k.kodlar.includes(vm))?.anahtar ?? kumeler[0]?.anahtar ?? null
  return { kumeler, acilis }
}

/**
 * Hazır arıza senaryoları (yan paneldeki düğmeler): her dağıtım switch'i tek başına + bütün çekirdekler birden.
 * Ağ karşılığı: dağıtım switch'i bir bölgenin tek geçidi olabilir (SPOF); iki çekirdeğin birden gitmesi
 * omurganın tamamen kopmasıdır. Eski HAZIR listesi bunları cihaz koduyla elle yazıyordu.
 */
export function hazirSenaryolar(cihazlar) {
  const senaryolar = cihazlar
    .filter((d) => d.tur === 'DISTRIBUTION')
    .map((d) => ({ ad: `${d.bolge ? `${d.bolge} bölge ` : ''}dağıtım switch'i (${d.kod}) arızası`, cihaz: [d.kod], hat: [] }))
  const cekirdekler = cihazlar.filter((d) => d.tur === 'CORE').map((d) => d.kod)
  if (cekirdekler.length >= 2) {
    const ad = cekirdekler.length === 2 ? 'İki çekirdek switch birden arızalı' : `${cekirdekler.length} çekirdek switch birden arızalı`
    senaryolar.push({ ad, cihaz: cekirdekler, hat: [] })
  }
  return senaryolar
}

/** Harita açılış merkezi: binaların ortalaması (fitBounds zaten hepsine sığdırır; bu yalnız ilk an). */
export function binalarinMerkezi(binalar) {
  if (!binalar.length) return [0, 0]
  return [ortalama(binalar.map((b) => b.enlem)), ortalama(binalar.map((b) => b.boylam))]
}

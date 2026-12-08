// Mantıksal ekrandaki yazma işlerinin saf yardımcıları (React ve API yok; birim testli: yazma.test.js).
// Ağ KURALI yoktur (hangi kablo olur, port dolu mu, hangi rol): onlar backend'de (adaylar ucu ve yazma yanıtları).
// Burada yalnız gösterim: bildirim metni, bırakılan noktanın binası, adaylara göre soluklaştırma, form farkı.
import { SAYAC_TANIMLARI } from './sayaclar.js'

/**
 * Yazma yanıtındaki önce/sonra özetten değişen sayaçlar: ["SPOF 25 → 26", ...].
 * Neden? Bir kablo silmenin asıl sonucu çoğu zaman yeni bir SPOF'tur (H2-K8); kullanıcı bunu hemen görmeli.
 */
export function ozetFarki(ozet) {
  if (!ozet?.once || !ozet?.sonra) return []
  return SAYAC_TANIMLARI
    .filter((t) => typeof ozet.once[t.anahtar] === 'number' && ozet.once[t.anahtar] !== ozet.sonra[t.anahtar])
    .map((t) => `${t.etiket} ${ozet.once[t.anahtar]} → ${ozet.sonra[t.anahtar]}`)
}

/**
 * Başarılı yazmanın bildirimi. yanit: {kayit, uyarilar, ozet}. Bu yazmanın getirdiği uyarı varsa sarı (uyari),
 * yoksa yeşil (basari). ayrintilar: uyarı mesajları + değişen sayaçlar.
 */
export function yazmaBildirimi(baslik, yanit) {
  const uyarilar = (yanit?.uyarilar ?? []).map((u) => u.mesaj)
  const fark = ozetFarki(yanit?.ozet)
  return {
    seviye: uyarilar.length ? 'uyari' : 'basari',
    baslik,
    mesaj: uyarilar.length ? ` Kaydedildi; ${uyarilar.length} yeni uyarı.` : ' Kaydedildi.',
    ayrintilar: [...uyarilar, ...fark],
  }
}

/**
 * Sürüklenen cihazın bırakıldığı bina: nokta (akış koordinatı) hangi bina grubunun içindeyse onun kodu; yoksa null.
 * Gruplar en üst düzey düğümlerdir (position mutlak); grubun içindeki cihazlar grupla aynı binadadır.
 */
export function birakilanBina(nokta, nodes) {
  const g = nodes.find((n) => n.type === 'grup' && nokta.x >= n.position.x && nokta.x <= n.position.x + n.width
    && nokta.y >= n.position.y && nokta.y <= n.position.y + n.height)
  return g ? g.data.bina : null
}

/**
 * Kablo çekerken ekranda ne soluk görünür? adaylar: Set<cihaz kodu>; temsil: cihaz → ekrandaki düğüm.
 * Bir düğüm, içinde (ya da kendisi) aday varsa "açık" kalır: kapalı grup ya da AP sayacı da aday taşıyabilir,
 * kablo bağlamak için kullanıcı onu açar. Kaynak hiç soluklaşmaz.
 * Dönüş: { acik: Set<düğüm kimliği>, dogrudan: Set<cihaz kodu> (bırakılabilecek görünür cihazlar) }
 */
export function adayGorunumu(adaylar, temsil, kaynak) {
  const acik = new Set([kaynak, temsil[kaynak]])
  const dogrudan = new Set()
  adaylar.forEach((kod) => {
    const t = temsil[kod]
    if (!t) return
    acik.add(t)
    if (t === kod) dogrudan.add(kod)
  })
  return { acik, dogrudan }
}

// Palet sırası: en sık eklenenler üstte (erişim katmanı), çekirdek en altta
const PALET_SIRASI = ['ACCESS', 'AP', 'SERVER_SWITCH', 'DISTRIBUTION', 'CORE']

/** Katalog modelleri → palet grupları [{tur, modeller: [...]}], PALET_SIRASI'na göre; bilinmeyen tür sona. */
export function paletGruplari(katalog) {
  const gruplar = new Map()
  katalog.forEach((m) => { if (!gruplar.has(m.tur)) gruplar.set(m.tur, []); gruplar.get(m.tur).push(m) })
  const sira = (t) => (PALET_SIRASI.includes(t) ? PALET_SIRASI.indexOf(t) : PALET_SIRASI.length)
  return [...gruplar.entries()].sort(([a], [b]) => sira(a) - sira(b) || (a < b ? -1 : 1))
    .map(([tur, modeller]) => ({ tur, modeller }))
}

/** Düzenleme formundan PATCH gövdesi: yalnız değişen alanlar (boş gövde 422 olurdu). IP boş = IP'yi kaldır (null). */
export function degisenAlanlar(eski, yeni) {
  const govde = {}
  ;['ad', 'model'].forEach((a) => { if ((yeni[a] ?? '') !== (eski[a] ?? '') && yeni[a]) govde[a] = yeni[a] })
  const kat = yeni.kat === '' || yeni.kat == null ? null : Number(yeni.kat)
  if (kat !== (eski.kat ?? null) && kat != null) govde.kat = kat
  const ip = (yeni.yonetim_ip ?? '').trim()
  if (ip !== (eski.yonetim_ip ?? '')) govde.yonetim_ip = ip === '' ? null : ip
  return govde
}

// adaylar ucunun elenme nedenleri → kullanıcıya gösterilecek metin (backend: alan/baglanti_adaylari.py NEDENLER)
export const ELENME_METNI = {
  'port-dolu': 'boş port yok',
  'ayni-kablo': 'bu iki cihaz arasında aynı türde kablo zaten var',
  'tanimsiz-tur': 'bu iki cihaz türü doğrudan bağlanamaz',
  'ust-hat-siniri': 'binanın birincil ve yedek üst hattı zaten var',
}

/**
 * Bir cihazdan neden kablo çekilemiyor? a: adaylar ucunun yanıtı. Kaynak doluysa "Boş port yok (1/1 dolu)",
 * değilse null. Neden burada hesap yok? "Dolu mu" kararı backend'in (kaynak_dolu); sayılar da onun yanıtından
 * (kaynak_port). Ekran yalnız metne çevirir: kural iki yerde olmasın (ADR-028).
 */
export function kaynakDoluMetni(a) {
  if (!a?.kaynak_dolu) return null
  const p = a.kaynak_port
  return p?.kapasite != null ? `Boş port yok (${p.kullanilan}/${p.kapasite} dolu)` : 'Boş port yok'
}

/**
 * Kablo çekerken soluk bir cihazın üzerine gelinince: neden bağlanamaz? a: kaynağın adaylar yanıtı, kod: hedef.
 * Dönüş: "MUH-AP001: boş port yok" ya da (elenmemişse) null.
 */
export function elenmeMetni(a, kod) {
  for (const [neden, kodlar] of Object.entries(a?.elenen ?? {})) {
    if (kodlar.includes(kod)) return `${kod}: ${ELENME_METNI[neden] ?? neden}`
  }
  return null
}

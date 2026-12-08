// Arıza simülasyonunun durumu (saf indirgeyici: durum + eylem → yeni durum).
// Simülasyon gerçek veriyi DEĞİŞTİRMEZ: yalnız "hangi cihazlar arızalı, hangi kablolar kopuk" listesini
// tutar; etkisini backend POST /senaryo hesaplar (alan/graf.py: Ctx.impact, doğrulayıcıyla aynı hesap).
// Neden indirgeyici (useReducer)? Durum değişikliklerinin hepsi tek yerde ve test edilebilir (ADR-026 K5).

import { hataGosterimi } from './hata_esleme.js'

export const BOS_SIMULASYON = { arizali: [], kopan: [] }

const degistir = (liste, kod) => (liste.includes(kod) ? liste.filter((x) => x !== kod) : [...liste, kod])

export function simulasyonIndirgeyici(durum, eylem) {
  switch (eylem.tur) {
    case 'cihaz':     return { ...durum, arizali: degistir(durum.arizali, eylem.kod) }
    case 'hat':       return { ...durum, kopan: degistir(durum.kopan, eylem.kod) }
    case 'senaryo':   return { arizali: [...eylem.cihaz], kopan: [...eylem.hat] }
    case 'sifirla':   return BOS_SIMULASYON
    default:          return durum
  }
}

import { DURUM_RENK } from '../tasarim/renkler.js'

/** Simülasyon açık mı? En az bir arızalı cihaz ya da kopuk kablo varsa. */
export const simulasyonAktif = (d) => (d?.arizali?.length ?? 0) + (d?.kopan?.length ?? 0) > 0

/**
 * Bina durumu senaryo sonucundan: 'ayakta' | 'kismi' | 'cevrimdisi' | 'yedekte'. Sonuç yoksa 'ayakta'.
 * 'yedekte': backend binayı ayakta sayıyor VE yedege_gecen_binalar listesinde (ADR-032; trafiği yedek hat taşıyor).
 * Kısmi ya da çevrimdışı bina yedekte görünmez (daha kötü durum öne geçer). Hesap yok, yalnız iki alanın birleşimi.
 */
export function binaDurumu(sonuc, kod) {
  const d = sonuc?.bina_durumu?.[kod] ?? 'ayakta'
  return d === 'ayakta' && sonuc?.yedege_gecen_binalar?.includes(kod) ? 'yedekte' : d
}

// Bina durumu → Mantıksal ekrandaki sınıf
const BINA_SINIFI = { cevrimdisi: 'sim-kopuk', kismi: 'sim-kismi', yedekte: 'sim-yedekte', ayakta: 'sim-etkisiz' }

/**
 * Mantıksal ekranda simülasyon sınıfları (P4). Hesap YOK: her şey /senaryo yanıtından (kopan_cihazlar, bina_durumu,
 * yedege_gecen_binalar, devreye_giren_yedekler) ve kullanıcının seçtiği arızalardan okunur; burada yalnız
 * "hangi düğüm/kenar hangi renkte" eşlemesi yapılır.
 * Girdi: durum {arizali, kopan}, sonuc (/senaryo), nodes ve edges (alan/yerlesim.js), temsil (cihaz → düğüm).
 * Çıktı: null (simülasyon kapalı ya da sonuç yok) ya da { dugum: Map<id, sınıf>, kenar: Map<id, sınıf> }.
 * Sınıflar: sim-arizali (kullanıcının bozduğu), sim-kopuk (çekirdeğe ulaşamayan), sim-kismi, sim-yedekte (bina) /
 * sim-yedek (devreye giren yedek hat), sim-etkisiz (sönük). Kapalı grupta arızalı cihaz varsa + sim-arizali-icerir.
 */
export function simulasyonGorunumu(durum, sonuc, nodes, edges, temsil) {
  if (!simulasyonAktif(durum) || !sonuc) return null
  const arizaliDugum = new Set(durum.arizali.map((k) => temsil[k] ?? k))
  const kopukDugum = new Set((sonuc.kopan_cihazlar ?? []).map((k) => temsil[k]).filter(Boolean))
  const kopanHat = new Set(durum.kopan)
  const yedekHat = new Set(sonuc.devreye_giren_yedekler ?? [])
  const binaOf = Object.fromEntries(nodes.filter((n) => n.type === 'grup').map((n) => [n.id, n.data.bina]))

  const dugum = new Map()
  nodes.forEach((n) => {
    let sinif
    if (n.type === 'grup') {
      sinif = BINA_SINIFI[binaDurumu(sonuc, n.data.bina)]
      if (arizaliDugum.has(n.id)) sinif += ' sim-arizali-icerir'
    } else if (arizaliDugum.has(n.id)) sinif = 'sim-arizali'
    else if (kopukDugum.has(n.id)) sinif = 'sim-kopuk'
    // yedeğe geçen binanın etkilenmeyen cihazları sönmez: bina vurgulu, içi okunur kalsın
    else if (binaDurumu(sonuc, binaOf[n.parentId]) === 'yedekte') sinif = ''
    else sinif = 'sim-etkisiz'
    dugum.set(n.id, sinif)
  })

  const kenar = new Map()
  edges.forEach((e) => {
    const kodlar = e.data?.kodlar ?? []
    const uc = [dugum.get(e.source) ?? '', dugum.get(e.target) ?? '']
    let sinif
    if (kodlar.some((k) => kopanHat.has(k))) sinif = 'sim-arizali'
    else if (kodlar.some((k) => yedekHat.has(k))) sinif = 'sim-yedek'
    // ucu kopuk ya da arızalı cihaz (ilk sınıf; "sim-arizali-icerir" bina rozetidir, ucu koparmaz)
    else if (uc.some((c) => ['sim-kopuk', 'sim-arizali'].includes(c.split(' ')[0]))) sinif = 'sim-kopuk'
    else sinif = 'sim-etkisiz'
    kenar.set(e.id, sinif)
  })
  return { dugum, kenar }
}

/**
 * Kenarın simülasyondaki çizgi stili: temel stil (kablo dili) + sınıf. Renkler tasarım dilinin durum renkleri:
 * arızalı / kopuk kırmızı (--durum-hata), devreye giren yedek yeşil (--durum-iyi), etkisiz sönük.
 */
export function simKenarStili(temel, sinif) {
  switch (sinif) {
    case 'sim-arizali': return { ...temel, stroke: DURUM_RENK.cevrimdisi, strokeDasharray: '3 6', strokeWidth: temel.strokeWidth + 1.5, opacity: 1 }
    case 'sim-kopuk':   return { ...temel, stroke: DURUM_RENK.cevrimdisi, opacity: 0.75 }
    case 'sim-yedek':   return { ...temel, stroke: DURUM_RENK.ayakta, strokeWidth: temel.strokeWidth + 2.5, opacity: 1 }
    case 'sim-etkisiz': return { ...temel, opacity: 0.12 }
    default:            return temel
  }
}

/**
 * Şeritteki özet: "3 bina koptu · 5 bina yedeğe geçti · 84 cihaz erişilemiyor" (sıfır olanlar yazılmaz,
 * hiçbiri yoksa "etkisi yok"). Sayılar /senaryo yanıtındaki listelerin uzunluğudur.
 */
export function simulasyonOzeti(sonuc) {
  if (!sonuc) return 'hesaplanıyor…'
  const parcalar = [
    [sonuc.cevrimdisi_binalar?.length, 'bina koptu'],
    [sonuc.kismi_binalar?.length, 'bina kısmi etkilendi'],
    [sonuc.yedege_gecen_binalar?.length, 'bina yedeğe geçti'],
    [sonuc.kopan_cihazlar?.length, 'cihaz erişilemiyor'],
  ].filter(([n]) => n > 0).map(([n, metin]) => `${n} ${metin}`)
  return parcalar.length ? parcalar.join(' · ') : 'etkisi yok (yedekli yollar taşıyor)'
}

/**
 * /senaryo hatasının bildirimi (8 Aralık). Aynı istek iki iş görür, hatası da iki ayrı şey anlatır:
 *  - simülasyon AÇIK: senaryo hesaplanamadı → backend'in mesajıyla simülasyon hatası (hataGosterimi).
 *  - simülasyon KAPALI: temel istek (boş arıza listesi) Harita/3B'nin bina renklerini verir; hatası "simülasyon
 *    hatası" değildir ama sessiz de kalmamalı: renkler varsayılan "ayakta"ya düşer ve kullanıcı yanılabilir.
 * Kaç kez bildirileceğine bileşen karar verir (bkz. bilesenler/SimulasyonSeridi.jsx); burada yalnız metin seçilir.
 */
export function senaryoHataBildirimi(hata, aktif) {
  if (aktif) return hataGosterimi(hata)
  return { seviye: 'uyari', baslik: 'Bina durumları hesaplanamadı', mesaj: ' Harita renkleri güncel olmayabilir.' }
}

/**
 * Senaryo hatası bildirilsin mi? (8 Aralık) Saf karar fonksiyonu; durum bileşende (useRef) tutulur.
 * Girdi: onceki {hata, temel} (son bildirilen hata nesnesi; temel hata bildirildi mi), {hata, aktif, gercekSonuc}
 *   gercekSonuc: bu isteğin kendi sonucu var (yer tutucu, yani önceki isteğin sonucu değil).
 * Çıktı: {bildir: bool, durum: yeni onceki}.
 * Kurallar:
 *  - simülasyon kapalıyken temel hata, temel istek yeniden başarılı olana kadar BİR KEZ (sorgu kendini yeniden dener;
 *    her başarısız deneme yeni bir hata nesnesidir, hepsini bildirmek gürültü olurdu);
 *  - simülasyon açıkken her yeni hata nesnesi bir kez (kullanıcının her arıza seçimi yeni bir denemedir);
 *  - aynı hata nesnesi (sekme değişti, ekran yeniden çizildi) hiç tekrar bildirilmez.
 */
export function senaryoHataKarari(onceki, { hata, aktif, gercekSonuc }) {
  let durum = onceki
  if (!aktif && !hata && gercekSonuc && durum.temel) durum = { ...durum, temel: false }   // temel istek düzeldi
  if (!hata || durum.hata === hata) return { bildir: false, durum }
  durum = { ...durum, hata }
  if (aktif) return { bildir: true, durum }
  if (durum.temel) return { bildir: false, durum }
  return { bildir: true, durum: { ...durum, temel: true } }
}

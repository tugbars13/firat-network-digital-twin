// Harita ekranında bina ekle / taşı ve zemin tercihinin saf yardımcıları (P5; React, Leaflet ve API yok).
// Birim testli: harita_duzenleme.test.js. Ağ KURALI yoktur (kod biçimi, kat sınırı, ikinci veri merkezi):
// onlar backend'de; 422'deki alan hataları forma yazılır. Burada yalnız gövde kurma ve gösterim var.

// Koordinat 6 ondalık (~0,1 m): tıklanan/sürüklenen noktanın 15 haneli kesri veriye taşınmasın (ADR-016: float)
const yuvarla = (x) => Math.round(x * 1e6) / 1e6

/** Leaflet noktası {lat, lng} → {enlem, boylam} (6 ondalık). */
export function konum(nokta) {
  return { enlem: yuvarla(nokta.lat), boylam: yuvarla(nokta.lng) }
}

/**
 * Bina formu + tıklanan nokta → POST gövdesi. Boş alan GÖNDERİLMEZ: zorunluysa backend 422 "Zorunlu alan" döner ve
 * form o alanın altına yazar (doğrulama tek yerde, backend'de). Sayı alanları sayıya çevrilir; kod büyük harfe.
 * Örnek: binaGovdesi({kod: 'spr', ad: 'Spor', tur: 'Spor tesisi', kat: '2', kullanici: ''}, {enlem: 38.67, boylam: 39.2})
 *        → {kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: 2, enlem: 38.67, boylam: 39.2}
 */
export function binaGovdesi(form, yer) {
  const govde = {}
  const metin = (a) => (form[a] ?? '').toString().trim()
  if (metin('kod')) govde.kod = metin('kod').toLocaleUpperCase('tr-TR')
  if (metin('ad')) govde.ad = metin('ad')
  if (metin('tur')) govde.tur = metin('tur')
  ;['kat', 'kullanici'].forEach((a) => { if (metin(a) !== '') govde[a] = Number(metin(a)) })
  if (form.ag_kapsaminda === false) govde.ag_kapsaminda = false     // varsayılan (true) gönderilmez
  return { ...govde, enlem: yer.enlem, boylam: yer.boylam }
}

/** Taşıma: yalnız konum değiştiyse PATCH gövdesi {enlem, boylam}; değişmediyse null (boş istek atılmaz). */
export function tasimaGovdesi(bina, yeni) {
  if (!yeni || (yeni.enlem === bina.enlem && yeni.boylam === bina.boylam)) return null
  return { enlem: yeni.enlem, boylam: yeni.boylam }
}

/**
 * Düzenleme formu → PATCH gövdesi: yalnız DEĞİŞEN alanlar (ad, tür, kat, kullanıcı). Kod değiştirilemez, hiç gönderilmez.
 * Neden yalnız değişenler? İstek neyi değiştirdiğini açıkça söyler (backend yalnız gönderilen alanları yazar; taslak
 * modunda da değişiklik listesi bu olur). Mantıksal'daki cihaz formuyla (alan/yazma.js: degisenAlanlar) aynı ilke.
 * Hiçbir şey değişmediyse {} döner: istek atılmaz (boş gövde backend'de 422 olurdu).
 * Boşaltılan alan "" olarak gider: kural backend'de (ad/tür/kat/kullanıcı boş olamaz → 422 → "Boş bırakılamaz").
 * Örnek: binaDegisenAlanlar({ad: 'Spor', kat: 2, ...}, {ad: 'Spor salonu', kat: '2', ...}) → {ad: 'Spor salonu'}
 */
export function binaDegisenAlanlar(eski, yeni) {
  const govde = {}
  const metin = (x) => (x ?? '').toString().trim()
  ;['ad', 'tur'].forEach((a) => { if (metin(yeni[a]) !== metin(eski[a])) govde[a] = metin(yeni[a]) })
  ;['kat', 'kullanici'].forEach((a) => {
    const y = metin(yeni[a])
    if (y === '') { if (metin(eski[a]) !== '') govde[a] = '' }
    else if (Number(y) !== Number(eski[a])) govde[a] = Number(y)
  })
  // Ağ kapsamı (ADR-035): alan yoksa kapsamda sayılır; yalnız değiştiyse gönderilir
  if (typeof yeni.ag_kapsaminda === 'boolean' && yeni.ag_kapsaminda !== (eski.ag_kapsaminda !== false)) {
    govde.ag_kapsaminda = yeni.ag_kapsaminda
  }
  return govde
}

/** Binada cihaz var mı (istemcinin bildiği listeye göre)? Boşsa silmeden önce kısa onay istenir. */
export function binaBosMu(cihazlar, kod) {
  return !cihazlar.some((d) => d.bina === kod)
}

/**
 * Boş bina silme onayı (Tuğba, 8 Aralık): OnayPenceresi'nin beklediği gösterim. İçi doluysa bu sorulmaz; backend 409 +
 * silinecekler listesi döner ve liste onayı açılır (istemcinin listesi eskiyse de güvenli: son söz backend'de).
 */
export function binaSilmeOnayi(kod) {
  return { baslik: 'Bina silinsin mi?', mesaj: `${kod} binası silinecek. Bu işlem geri alınamaz.`, evetMetni: 'Sil' }
}

/** Şekli olmayan binalar (API'den eklenenler): Harita'da işaretlenir, 3B'de kutu çizilir (ADR-029). */
export function sekilsizBinalar(binalar, sekiller) {
  const var_ = new Set((sekiller?.features ?? []).map((f) => f.properties?.kod))
  return new Set(binalar.filter((b) => !var_.has(b.kod)).map((b) => b.kod))
}

// --- zemin tercihi (K14): varsayılan karosuz koyu zemin, OSM katmanı isteğe bağlı ve tarayıcıda hatırlanır ---
export const ZEMIN_ANAHTARI = 'harita.osm'

/**
 * Kayıtlı OSM tercihi. depo: localStorage benzeri. Okunamazsa (gizli pencere, kapalı depolama, bozuk değer)
 * varsayılan: kapalı. Neden kapalı? Karo dış bir sunucudan gelir (OSM kullanım kuralları); istemeyen indirmesin.
 */
export function zeminTercihiOku(depo) {
  try { return depo?.getItem(ZEMIN_ANAHTARI) === '1' } catch { return false }
}

/** Tercihi yazar; yazılamazsa sessizce geçer (tercih yalnız bu oturumda geçerli kalır). */
export function zeminTercihiYaz(depo, acik) {
  try { depo?.setItem(ZEMIN_ANAHTARI, acik ? '1' : '0') } catch { /* depolama kapalı: yok say */ }
}

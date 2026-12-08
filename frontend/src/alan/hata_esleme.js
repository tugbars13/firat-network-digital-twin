// API hatasını kullanıcıya NASIL gösterileceğine çeviren saf fonksiyon (ADR-026; plan "Hata gösterimi").
// Girdi: ApiHatasi benzeri nesne {durum, message, hatalar, ayrinti, alanHatalari}. Çıktı: gösterim tarifi.
//
// Gösterim türleri:
//   'serit'    : üst çubuğun altında kalıcı şerit (sorun geçene kadar durur; yazma düğmeleri kapanır)
//   'onay'     : onay penceresi (409 + silinecekler listesi → "?zincir=true" ile tekrar)
//   'bildirim' : köşede kısa bildirim
// Neden saf fonksiyon? Hangi kodun nasıl gösterileceği bir kuraldır; bileşenden ayrı olunca birim test edilir.

const ZINCIR_ALANLARI = [['cihazlar', 'cihaz'], ['baglantilar', 'bağlantı']]

/**
 * pydantic alan hatası → formda alanın altına yazılacak Türkçe metin. Backend'in mesajları İngilizcedir
 * ("Field required"); kural yine backend'dedir, burada yalnız sık türlerin metni çevrilir, bilinmeyen tür olduğu gibi kalır.
 * Örnek: {type: 'greater_than_equal', ctx: {ge: 1}} → "En az 1 olmalı"
 */
export function alanMesaji(h) {
  const c = h?.ctx ?? {}
  // Düzenlemede boşaltılan sayı alanı "" olarak gider; pydantic onu "sayı değil" sayar, kullanıcıya asıl anlamı söylenir
  if (h?.input === '' && ['int_parsing', 'float_parsing', 'enum'].includes(h?.type)) return 'Boş bırakılamaz'
  switch (h?.type) {
    case 'missing': return 'Zorunlu alan'
    case 'string_pattern_mismatch': return 'Biçim uygun değil'
    case 'string_too_short': return 'Boş bırakılamaz'
    case 'string_too_long': return `En fazla ${c.max_length} karakter`
    case 'greater_than_equal': return `En az ${c.ge} olmalı`
    case 'less_than_equal': return `En fazla ${c.le} olmalı`
    case 'int_parsing': case 'int_from_float': case 'float_parsing': return 'Sayı olmalı'
    case 'enum': return 'Listeden seçin'
    default: return h?.msg ?? 'Geçersiz değer'
  }
}

/**
 * Kural bulgularından form alanı hataları (H3 P7a/P7b): backend bulgusu `alan` taşıyorsa (katalog kuralları) mesaj o
 * alanın altına, ipucu da onun altına yazılır. Mesajın başındaki öğe adı ("Yeni model: ...") alanın altında tekrar
 * edilmez. Kural yine backend'dedir; burada yalnız hangi metnin nereye yazılacağı seçilir.
 * Dönüş: { alanlar: {alan: mesaj}, ipuclari: {alan: ipucu} } (aynı alanda birden çok bulgu: ilki).
 */
export function kuralAlanlari(hatalar) {
  const alanlar = {}
  const ipuclari = {}
  for (const b of hatalar ?? []) {
    if (!b?.alan || b.alan in alanlar) continue
    const onek = b.oge ? `${b.oge}: ` : null
    alanlar[b.alan] = onek && b.mesaj?.startsWith(onek) ? b.mesaj.slice(onek.length) : b.mesaj
    if (b.ipucu) ipuclari[b.alan] = b.ipucu
  }
  return { alanlar, ipuclari }
}

export function hataGosterimi(hata) {
  const durum = hata?.durum ?? null
  const mesaj = hata?.message || 'Bilinmeyen hata'
  const kuralMesajlari = (hata?.hatalar ?? []).map((b) => b.mesaj)

  if (durum === null) {
    return { tur: 'serit', seviye: 'hata', kimlik: 'baglanti', baslik: 'Backend\'e ulaşılamadı', mesaj }
  }
  if (durum === 503) {
    return { tur: 'serit', seviye: 'hata', kimlik: 'veritabani', baslik: 'Veritabanına ulaşılamadı', mesaj }
  }
  if (durum === 403) {
    // korunan örnek kampüs (ADR-031): ekran düğmeleri zaten kapalıdır; buraya ancak eski bir sayfadan gelinir
    return { tur: 'bildirim', seviye: 'uyari', kimlik: 'korunan', baslik: 'Salt okunur örnek kampüs', mesaj }
  }
  if (durum === 405) {
    return { tur: 'serit', seviye: 'uyari', kimlik: 'salt-okunur', baslik: 'Salt okunur (CSV deposu)', mesaj }
  }
  if (durum === 409) {
    const ayrinti = hata.ayrinti ?? {}
    const gruplar = ZINCIR_ALANLARI
      .filter(([alan]) => Array.isArray(ayrinti[alan]))
      .map(([alan, ad]) => ({ alan, ad, kodlar: ayrinti[alan] }))
    if (gruplar.length) {
      // H2-K15 / karar 7: içi dolu bina ya da bağlı cihaz silme → kullanıcı listeyi görüp onaylar
      const ozet = gruplar.map((g) => `${g.kodlar.length} ${g.ad}`).join(' ve ')
      return { tur: 'onay', seviye: 'uyari', baslik: 'Birlikte silinecekler var', mesaj, ozet, gruplar }
    }
    const k = kuralAlanlari(hata.hatalar)
    return { tur: 'bildirim', seviye: 'hata', baslik: 'Çakışma', mesaj, ayrintilar: kuralMesajlari,
      ...(Object.keys(k.alanlar).length ? { alanlar: k.alanlar, alanIpuclari: k.ipuclari } : {}) }
  }
  if (durum === 422) {
    // pydantic: loc = ['body', 'alan_adi'] → {alan_adi: mesaj}; forma yazılır
    const alanlar = Object.fromEntries((hata.alanHatalari ?? [])
      .filter((h) => Array.isArray(h.loc) && h.loc.length)
      .map((h) => [String(h.loc[h.loc.length - 1]), alanMesaji(h)]))
    // kural bulguları (alan taşıyanlar) da forma; pydantic hatası aynı alandaysa o önce gelir (tip hatası daha temel)
    const k = kuralAlanlari(hata.hatalar)
    return { tur: 'bildirim', seviye: 'hata', baslik: 'Geçersiz istek', mesaj, ayrintilar: kuralMesajlari,
      alanlar: { ...k.alanlar, ...alanlar }, alanIpuclari: k.ipuclari }
  }
  if (durum === 404) {
    return { tur: 'bildirim', seviye: 'uyari', baslik: 'Kayıt bulunamadı', mesaj }
  }
  return { tur: 'bildirim', seviye: 'hata', baslik: `Hata (${durum})`, mesaj, ayrintilar: kuralMesajlari }
}

/**
 * Üst çubuğun altındaki kalıcı şerit: GET /api/saglik yanıtına ya da onun hatasına göre (yoksa null).
 * - backend'e ulaşılamıyor / 503 → kırmızı şerit (hataGosterimi ile aynı)
 * - veritabanı erişilemiyor → kırmızı şerit (Docker kapalı; okuma da 503 döner)
 * - CSV deposu → sarı şerit: okuma çalışır, yazma 405 döner (CLAUDE.md "Çalıştırma")
 * - korunan kampüs (kampüs yanıtında salt_okunur, ADR-031) → mavi bilgi şeridi; deneme kampüsü varsa geçiş
 *   bağlantısı (gecis). Hangi kampüsün korunduğunu ekran bilmez: backend'in kampüs yanıtı söyler.
 */
export function saglikSeridi(saglik, hata, kampus = null) {
  if (hata) {
    const g = hataGosterimi(hata)
    return g.tur === 'serit' ? g : null
  }
  if (!saglik) return null
  if (saglik.veritabani === 'erişilemiyor') {
    return { tur: 'serit', seviye: 'hata', kimlik: 'veritabani', baslik: 'Veritabanına ulaşılamadı',
      mesaj: 'Docker Desktop açık mı? Proje klasöründe "docker compose up -d" çalıştırın.' }
  }
  if (saglik.depo === 'csv') {
    return { tur: 'serit', seviye: 'uyari', kimlik: 'salt-okunur', baslik: 'Salt okunur (CSV deposu)',
      mesaj: 'Veriler data/ klasöründeki CSV dosyalarından okunuyor; düzenleme kapalı (.env: DEPO_TURU=sql).' }
  }
  if (kampus?.salt_okunur) {
    const gecis = kampus.deneme_kampusu ?? null
    return { tur: 'serit', seviye: 'bilgi', kimlik: 'korunan', baslik: 'Salt okunur örnek kampüs',
      mesaj: gecis ? 'denemeler için' : 'bu kampüste düzenleme kapalı', gecis }
  }
  return null
}

/**
 * Bu kampüste yazma düğmeleri açık mı? Veritabanı deposu erişilebilir VE kampüs korunmuyor (salt_okunur değil).
 * Kampüs bilgisi henüz gelmediyse kapalı (düğme önce görünüp sonra kaybolmasın). Backend yine son sözü söyler.
 */
export function yazilabilirMi(saglik, kampus) {
  return saglik?.depo === 'sql' && saglik?.veritabani === 'erişilebilir' && !!kampus && !kampus.salt_okunur
}

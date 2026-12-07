// API hatasını kullanıcıya NASIL gösterileceğine çeviren saf fonksiyon (ADR-026; plan "Hata gösterimi").
// Girdi: ApiHatasi benzeri nesne {durum, message, hatalar, ayrinti, alanHatalari}. Çıktı: gösterim tarifi.
//
// Gösterim türleri:
//   'serit'    : üst çubuğun altında kalıcı şerit (sorun geçene kadar durur; yazma düğmeleri kapanır)
//   'onay'     : onay penceresi (409 + silinecekler listesi → "?zincir=true" ile tekrar)
//   'bildirim' : köşede kısa bildirim
// Neden saf fonksiyon? Hangi kodun nasıl gösterileceği bir kuraldır; bileşenden ayrı olunca birim test edilir.

const ZINCIR_ALANLARI = [['cihazlar', 'cihaz'], ['baglantilar', 'bağlantı']]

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
    return { tur: 'bildirim', seviye: 'hata', baslik: 'Çakışma', mesaj, ayrintilar: kuralMesajlari }
  }
  if (durum === 422) {
    // pydantic: loc = ['body', 'alan_adi'] → {alan_adi: mesaj}; forma yazılır
    const alanlar = Object.fromEntries((hata.alanHatalari ?? [])
      .filter((h) => Array.isArray(h.loc) && h.loc.length)
      .map((h) => [String(h.loc[h.loc.length - 1]), h.msg]))
    return { tur: 'bildirim', seviye: 'hata', baslik: 'Geçersiz istek', mesaj, ayrintilar: kuralMesajlari, alanlar }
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
 */
export function saglikSeridi(saglik, hata) {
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
  return null
}

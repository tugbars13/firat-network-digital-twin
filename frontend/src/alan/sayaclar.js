// Üst çubuktaki sağlık sayaçları (arayuz_tasarimi.md bölüm 2). kisa: dar ekranda (< 1280 px) gösterilen etiket. Kaynak: GET /uyarilar → ozet
// (backend alan/ag_modeli.py: AgModeli.ozet; her yazma yanıtındaki "önce/sonra" özetle aynı alanlar).
//
// Ağ karşılıkları:
//   spof                : tek başına arızası bir binayı kopartan cihaz/kablo sayısı (tek hata noktası)
//   yedeksiz_bina       : bina hattının birincil ya da yedeğinden biri eksik olan bina sayısı
//   asiri_abonelik_20_1 : erişim katmanında 20:1 aşırı abonelik eşiğini aşan bina sayısı
//   cevrimdisi_bina     : şu an çekirdeğe ulaşamayan bina sayısı

export const SAYAC_TANIMLARI = [
  { anahtar: 'spof', etiket: 'SPOF', kisa: 'SPOF', aciklama: 'Tek hata noktası: tek başına arızası bir binayı kopartan cihaz ya da kablo', seviye: 'hata' },
  { anahtar: 'yedeksiz_bina', etiket: 'Yedeksiz bina', kisa: 'Yedeksiz', aciklama: 'Bina hattının birincil ya da yedeğinden biri eksik', seviye: 'uyari' },
  { anahtar: 'asiri_abonelik_20_1', etiket: '20:1 aşımı', kisa: '20:1', aciklama: 'Erişim katmanında 20:1 aşırı abonelik eşiğini aşan bina', seviye: 'uyari' },
  { anahtar: 'cevrimdisi_bina', etiket: 'Çevrimdışı bina', kisa: 'Çevrimdışı', aciklama: 'Çekirdeğe ulaşamayan bina', seviye: 'hata' },
]

/** ozet → [{...tanım, deger, durum}]; durum 'iyi' (0), tanımın seviyesi (>0) ya da 'bilinmiyor' (veri yok). */
export function sayaclariHazirla(ozet) {
  return SAYAC_TANIMLARI.map((t) => {
    const deger = ozet?.[t.anahtar]
    const durum = typeof deger !== 'number' ? 'bilinmiyor' : deger === 0 ? 'iyi' : t.seviye
    return { ...t, deger: typeof deger === 'number' ? deger : null, durum }
  })
}

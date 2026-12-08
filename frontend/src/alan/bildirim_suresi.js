// Bildirimin ekranda kalma süresi (P6b, 8 Aralık kararı). Saf fonksiyon; testi alan/bildirim_suresi.test.js.
//   basari                         → 4 sn: "Kaydedildi" kısa bir onaydır; ayrıntısı en çok değişen sayaçlardır
//   uyari / hata + madde listesi   → 8 sn: yeni uyarılar ya da kural mesajları okunacak kadar kalmalı
//   diğerleri (tek satırlık uyarı/hata) → 7 sn (önceki tek süre)
// Her bildirimde ✕ düğmesi vardır (klavyeyle de kapatılır); süre yalnız kendiliğinden kapanma içindir.
export const SURE_MS = { basari: 4000, liste: 8000, varsayilan: 7000 }

export function bildirimSuresi(b) {
  if (b?.seviye === 'basari') return SURE_MS.basari
  if ((b?.ayrintilar?.length ?? 0) > 0) return SURE_MS.liste
  return SURE_MS.varsayilan
}

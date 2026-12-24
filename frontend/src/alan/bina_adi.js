// Binanın ekrandaki adı ve etiketi (ADR-038). Saf; Harita, 3B ve panel aynı kuralı kullanır.
//
// Adı açık veriden gelmeyen ve elle de girilmemiş bina "Adsız yapı"dır: haritada etiketi yoktur, sistem kodu (B012)
// yalnız panelde küçük yazılır. Neden numaralı ad ("Bina 12") yok? Gerçek ad sanılıyordu.

/** Örnek: adsizMi({ ad: 'Adsız yapı' }) → true */
export function adsizMi(bina) {
  return !bina?.ad || bina.ad === 'Adsız yapı'
}

const EN_UZUN = 34

/**
 * Haritadaki etiket: ağ binasında kısa kodu (VET), kodu sistemin verdiği adlı binada adı, adsız yapıda null.
 * Örnek: binaEtiketi({ kod: 'VET', ad: 'Veteriner Fakültesi' }) → 'VET'; binaEtiketi({ kod: 'B151', ad: 'Kütüphane' })
 *        → 'Kütüphane'; binaEtiketi({ kod: 'B012', ad: 'Adsız yapı' }) → null
 */
export function binaEtiketi(bina) {
  if (adsizMi(bina)) return null
  if (!/^B\d+$/.test(bina.kod)) return bina.kod
  return bina.ad.length > EN_UZUN ? `${bina.ad.slice(0, EN_UZUN - 1).trimEnd()}…` : bina.ad
}

// Binanın ekrandaki adı ve etiketi (ADR-038). Saf; Harita, 3B ve panel aynı kuralı kullanır.
//
// Adı açık veriden gelmeyen ve elle de girilmemiş bina "Adsız yapı"dır: haritada etiketi yoktur, sistem kodu (B012)
// yalnız panelde küçük yazılır. Neden numaralı ad ("Bina 12") yok? Gerçek ad sanılıyordu.

/** Örnek: adsizMi({ ad: 'Adsız yapı' }) → true */
export function adsizMi(bina) {
  return !bina?.ad || bina.ad === 'Adsız yapı'
}

const EN_UZUN = 36
// Baştaki "<bir iki sözcük> Üniversitesi" öneki: kampüsteki her binada aynı olduğu için etikette bilgi taşımaz.
// Belirli bir üniversite adı yazılmadı: araç başka kampüslerde de kullanılır. ASCII yazım da tanınır ("Universitesi").
const UNIVERSITE_ONEKI = /^(?:\S+\s+){1,2}[ÜU]n[iıİ]vers[iıİ]tes[iıİ]\s+(?=\S)/iu

// Etikette bilgi taşımayan son ekler: parantez içi açıklama, "Dekanlığı", "Bölümü"
const SON_EK = /\s*\([^)]*\)$|\s+(?:Dekanlığı|Bölümü)$/iu
// "… hastanesi Acil servisi" → "Acil servisi"
const HASTANE_ONEKI = /^.*hastanesi\s+(?=acil\s)/iu

/**
 * Haritadaki etiket (2B ve 3B): her zaman binanın ADI; kod yalnız panelde görünür (24 Aralık). Üniversite öneki ve "Dekanlığı",
 * "Bölümü" gibi ekler atılır, uzun ad kısaltılır, adsız yapının etiketi yoktur (null). Kayıtlı ad değişmez: tam ad panelde ve ipucunda.
 * Örnek: binaEtiketi({ kod: 'VET', ad: 'Fırat Üniversitesi Veteriner Fakültesi' }) → 'Veteriner Fakültesi'
 */
export function binaEtiketi(bina) {
  if (adsizMi(bina)) return null
  const ad = bina.ad.trim().replace(UNIVERSITE_ONEKI, '').replace(HASTANE_ONEKI, '').replace(SON_EK, '')
  return ad.length > EN_UZUN ? `${ad.slice(0, EN_UZUN - 1).trimEnd()}…` : ad
}

// Kullanıcıya gösterilen Türkçe adlar (backend'in teknik kodları → ekran metni).

export const DURUM_AD = { ayakta: 'Ayakta', kismi: 'Kısmi etkilenmiş', cevrimdisi: 'Çevrimdışı', yedekte: 'Yedeğe geçti (yedek hat taşıyor)' }

export const TUR_AD = {
  CORE: 'Çekirdek switch', DISTRIBUTION: 'Dağıtım switch', ACCESS: 'Erişim switch',
  SERVER_SWITCH: 'Sunucu switch', AP: 'Kablosuz erişim noktası',
}

export const KAYNAK_AD = {
  OpenStreetMap: 'OpenStreetMap',
  'haritadan elle ölçüldü (yaklaşık)': 'Haritadan elle ölçüldü (yaklaşık)',
  'temsilî': 'Temsilî (gerçek ölçüm yok)',
  'şekilsiz (kutu)': 'Şekli yok, basit kutu (kat × 3,5 m)',
}

/**
 * Kampüsün üst çubukta gösterilen kısa adı: parantezden önceki kısım.
 * "Fırat Üniversitesi (örnek kampüs, sentetik veri)" → "Fırat Üniversitesi". Uzun ad ve "sentetik" ibaresi
 * açılır listede ve ipucunda görünür (dar ekranda üst çubuk sığsın diye, 7 Aralık).
 */
export function kampusKisaAd(ad) {
  const kisa = (ad ?? '').split(' (')[0].trim()
  return kisa || ad || ''
}

export const BAGLANTI_TUR_AD = {
  CORE_INTERCONNECT: 'Çekirdekler arası', DIST_CORE: 'Dağıtım–çekirdek', BUILDING_UPLINK: 'Bina üst hattı',
  SERVER_UPLINK: 'Sunucu üst hattı', ACCESS_RING: 'Bina içi halka', AP_ACCESS: 'AP bağlantısı',
}

export const KABLO_CINS_AD = { 'tek-modlu': 'Tek modlu fiber', 'cok-modlu': 'Çok modlu fiber', bakir: 'Bakır', bilinmiyor: 'Bilinmiyor' }

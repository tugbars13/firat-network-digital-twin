// 2B ve 3B görünümün ortak kullandığı sabitler, böylece ikisi aynı dili konuşur

// Gösterilen kampüs (adreslerde: /api/kampusler/firat/...). İkinci örnek kampüs (H4) gelince
// arayüzde kampüs seçimi buradan değişecek.
export const VARSAYILAN_KAMPUS = 'firat'

export const DURUM_RENK = { ayakta: '#3FA66B', kismi: '#E9A23B', cevrimdisi: '#D9534F' }
// 3B binalar için daha yumuşak, pastel tonlar (danışman görselliğe önem veriyor)
export const DURUM_RENK_3B = { ayakta: '#8FCB9F', kismi: '#E8B978', cevrimdisi: '#D98A86' }
export const DURUM_AD = { ayakta: 'Ayakta', kismi: 'Kısmi etkilenmiş', cevrimdisi: 'Çevrimdışı' }

export const TUR_AD = {
  CORE: 'Çekirdek switch', DISTRIBUTION: 'Dağıtım switch', ACCESS: 'Erişim switch',
  SERVER_SWITCH: 'Sunucu switch', AP: 'Kablosuz erişim noktası',
}

// Veri merkezi ve dağıtım switch'i barındıran binalar: 3B'de kenar çizgisiyle ayrıca vurgulanır
export const OMURGA_BINA = { BIDB: '#4A3FBF', MUH: '#1F7A6B', TEK: '#1F7A6B', REK: '#1F7A6B' }

// Cephe stilleri: her binaya koduna göre SABİT (rastgele değil) atanan 4 tarzdan biri.
// Kırma çatılar her zaman kiremit renginde kalır — bu yalnızca duvar/pencere rengini değiştirir.
export const CEPHE_STILLERI = [
  { ad: 'krem sıva', duvar: '#F2ECDF', pencereGunduz: '#5E6B78' },
  { ad: 'tuğla kırmızısı', duvar: '#A8694E', pencereGunduz: '#3B2E28' },
  { ad: 'açık gri beton', duvar: '#C9CBC6', pencereGunduz: '#4A5258' },
  { ad: 'koyu camlı', duvar: '#4F5B66', pencereGunduz: '#1B2228' },
]

export const KAYNAK_AD = {
  OpenStreetMap: 'OpenStreetMap',
  'haritadan elle ölçüldü (yaklaşık)': 'Haritadan elle ölçüldü (yaklaşık)',
  'temsilî': 'Temsilî (gerçek ölçüm yok)',
}

export const HAZIR = [
  { ad: 'Orta bölge dağıtım switch\'i (TEK-DS01) arızası', cihaz: ['TEK-DS01'], hat: [] },
  { ad: 'Batı bölge dağıtım switch\'i (MUH-DS01) arızası', cihaz: ['MUH-DS01'], hat: [] },
  { ad: 'İki çekirdek switch birden arızalı', cihaz: ['BIDB-CS01', 'BIDB-CS02'], hat: [] },
]

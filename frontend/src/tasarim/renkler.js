// JS tarafındaki renkler (Leaflet ve Three.js CSS değişkeni okuyamaz). Değerler tasarim/degiskenler.css ile aynı.

// 2B harita: durum renkleri tasarım dilindeki durum renkleridir (arayuz_tasarimi.md bölüm 1)
// yedekte (P4, ADR-032): yedek hat sayesinde ayakta; rengi "yedekli / ayakta" yeşili, vurgusu görünümde (kalın kenar)
export const DURUM_RENK = { ayakta: '#34D399', kismi: '#FBBF24', cevrimdisi: '#F87171', yedekte: '#34D399' }
// simülasyonda etkilenmeyen bina (sönük gri; tasarımdaki ikincil metin rengi)
export const ETKISIZ_RENK = '#8B9BB8'
// 3B binalar için daha yumuşak, pastel tonlar (3B eklemeleri P10'da tasarım diline uyarlanacak)
export const DURUM_RENK_3B = { ayakta: '#8FCB9F', kismi: '#E8B978', cevrimdisi: '#D98A86', yedekte: '#8FCB9F' }

// Cephe stilleri: her binaya koduna göre SABİT (rastgele değil) atanan 4 tarzdan biri.
// Kırma çatılar her zaman kiremit renginde kalır — bu yalnızca duvar/pencere rengini değiştirir.
export const CEPHE_STILLERI = [
  { ad: 'krem sıva', duvar: '#F2ECDF', pencereGunduz: '#5E6B78' },
  { ad: 'tuğla kırmızısı', duvar: '#A8694E', pencereGunduz: '#3B2E28' },
  { ad: 'açık gri beton', duvar: '#C9CBC6', pencereGunduz: '#4A5258' },
  { ad: 'koyu camlı', duvar: '#4F5B66', pencereGunduz: '#1B2228' },
]

// Kablo renkleri (arayuz_tasarimi.md bölüm 1 "Kablo çizimi"): tek modlu mavi, çok modlu mor, bakır gri.
// Çok modlu için tasarımdaki "taslakta değişen" morundan (#A78BFA) ayrı bir ton seçildi: H4'te taslak vurgusuyla karışmasın.
export const KABLO_RENK = {
  'tek-modlu': '#38BDF8', 'cok-modlu': '#C084FC', bakir: '#64748B', bilinmiyor: '#8B9BB8', spof: '#F87171',
}

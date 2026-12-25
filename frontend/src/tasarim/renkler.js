// JS tarafındaki renkler (Leaflet ve Three.js CSS değişkeni okuyamaz). Değerler tasarim/degiskenler.css ile aynı.

// 2B harita: durum renkleri tasarım dilindeki durum renkleridir (arayuz_tasarimi.md bölüm 1)
// yedekte (P4, ADR-032): yedek hat sayesinde ayakta; rengi "yedekli / ayakta" yeşili, vurgusu görünümde (kalın kenar)
export const DURUM_RENK = { ayakta: '#34D399', kismi: '#FBBF24', cevrimdisi: '#F87171', yedekte: '#34D399' }
// simülasyonda etkilenmeyen bina (sönük gri; tasarımdaki ikincil metin rengi)
export const ETKISIZ_RENK = '#8B9BB8'
// Ağ kapsamı dışındaki bina (ADR-035): ağ ve analiz rengi taşımaz; koyu zeminde seçilir ama durum renkleriyle karışmaz
export const KAPSAM_DISI_RENK = '#4B5563'
export const KAPSAM_DISI_KENAR = '#6B7280'
// 3B binalar için daha yumuşak, pastel tonlar (3B eklemeleri P10'da tasarım diline uyarlanacak)
export const DURUM_RENK_3B = { ayakta: '#8FCB9F', kismi: '#E8B978', cevrimdisi: '#D98A86', yedekte: '#8FCB9F' }

// Cephe stilleri: her binaya koduna göre SABİT (rastgele değil) atanan 4 tarzdan biri.
// Kırma çatılar her zaman kiremit renginde kalır — bu yalnızca duvar/pencere rengini değiştirir.
export const CEPHE_STILLERI = [
  // 14 Aralık (3B Seviye 1): gerçekçi ama sade, açık krem/bej tonlar; binalar durum rengini cepheye hafifçe karıştırır
  { ad: 'krem sıva', duvar: '#F1E9DA', pencereGunduz: '#5E6B78' },
  { ad: 'bej sıva', duvar: '#E8DCC6', pencereGunduz: '#4F5A66' },
  { ad: 'kum taşı', duvar: '#E2D5BC', pencereGunduz: '#55606B' },
  { ad: 'açık taş', duvar: '#ECE6DA', pencereGunduz: '#4A5560' },
]

// 3B sahne (14 Aralık, Seviye 1): gökyüzü ve sis aynı renk (ufuk yumuşak kaybolur); zemin adaçayı-gri, binalardan ayrı;
// çatılar koyu gri; kenar çizgisi şekilleri seçtirir. Durum rengi cepheye DURUM_KARISIM oranında karışır.
export const SAHNE_3B = {
  gokyuzu: { gunduz: '#D3E1EE', gece: '#0F1420' },
  etiket: { gunduz: { halo: '#FFFFFF', yazi: '#20242B' }, gece: { halo: '#0B1220', yazi: '#FFFFFF' } },
  zemin: { gunduz: '#B9C4AE', gece: '#4E5862' },
  kapsamDisiDuvar: { gunduz: '#EAE4D6', gece: '#59616D' }, // gece zemine yakın: ağ binaları ve kemerler öne çıksın
  kapsamDisiCati: { gunduz: '#A39D91', gece: '#4A515C' },   // soluk: kapsam dışı bina baştan sona sade
  cati: { gunduz: '#737A82', gece: '#2A2E34' },
  kiremit: '#A9573A',                                     // kiremit türleri (alan/sahne3b.js: catiRengiCinsi)
  kiremitSoluk: { gunduz: '#B98670', gece: '#54494A' },    // kapsam dışı binada kiremit (soluk)
  kenar: '#3C424A',
}
export const DURUM_KARISIM = 0.38

// 3B zemin katmanları (Seviye 2, 14 Aralık; OSM verisi, renkler görsel tercih). [gündüz, gece]
export const ZEMIN_3B = {
  disarisi: ['#DDDED6', '#252A30'],   // kampüs sınırının dışı: soluk, sade (örtü rengi)
  yesil: ['#A3BE8C', '#34473A'],
  orman: ['#7E9F6C', '#2A3C2F'],
  saha: ['#8CBB6E', '#30483A'],
  otopark: ['#CBC8BF', '#3B3F45'],
  su: ['#8FB8D8', '#24394D'],
  yol: ['#EEECE5', '#6E7785'],
}
export const DISARI_ORTU_OPAKLIK = 0.62

// Kablo renkleri (arayuz_tasarimi.md bölüm 1 "Kablo çizimi"): tek modlu mavi, çok modlu mor, bakır gri.
// Çok modlu için tasarımdaki "taslakta değişen" morundan (#A78BFA) ayrı bir ton seçildi: H4'te taslak vurgusuyla karışmasın.
export const KABLO_RENK = {
  'tek-modlu': '#38BDF8', 'cok-modlu': '#C084FC', bakir: '#64748B', bilinmiyor: '#8B9BB8', spof: '#F87171',
}

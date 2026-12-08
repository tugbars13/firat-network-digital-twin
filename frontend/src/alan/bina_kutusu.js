// Şekli olmayan binanın 3B kutusu (ADR-029, P5). Saf fonksiyon: React ve Three.js yok (bina_kutusu.test.js).
//
// Neden? API'den (Harita'da "Bina ekle") eklenen binanın OSM ya da temsilî şekli yoktur; 3B'de hiç çizilmese
// kullanıcı eklediği binayı göremezdi. Kutu, 3B sahnesinin beklediği şekil biçiminde (GeoJSON Feature + parcalar)
// üretilir; böylece sahne onu diğer binalar gibi işler (çakışma ölçeği, etiket, tıklama, durum rengi).
import { metrePerDegLon } from './geo.js'

export const KUTU_KENAR_M = 24             // tasarım varsayımı: küçük bir binanın tabanı (Fırat'ın en küçük şablonu ~25 m)
export const KAT_YUKSEKLIGI_M = 3.5        // ADR-029: mevcut veriyle aynı oran (BIDB 3 kat = 10,5 m)
export const KUTU_KAYNAGI = 'şekilsiz (kutu)'

/**
 * bina {kod, ad, kat, enlem, boylam} → binanın noktasını ortalayan KUTU_KENAR_M kare tabanlı, kat × 3,5 m yüksek
 * şekil. Koordinatlar GeoJSON sırasıyla [boylam, enlem].
 * Örnek: kutuSekli({kod: 'SPR', kat: 2, enlem: 38.67, boylam: 39.2}).properties.yukseklik_m → 7
 */
export function kutuSekli(bina) {
  const enlem = Number(bina.enlem), boylam = Number(bina.boylam)
  const yariE = KUTU_KENAR_M / 2 / 111320                    // enlem derecesi başına ~111,32 km
  const yariB = KUTU_KENAR_M / 2 / metrePerDegLon(enlem)
  const halka = [[boylam - yariB, enlem - yariE], [boylam + yariB, enlem - yariE],
    [boylam + yariB, enlem + yariE], [boylam - yariB, enlem + yariE], [boylam - yariB, enlem - yariE]]
  const yukseklik = Math.max(1, Number(bina.kat) || 1) * KAT_YUKSEKLIGI_M
  return {
    type: 'Feature',
    properties: { kod: bina.kod, ad: bina.ad, kaynak: KUTU_KAYNAGI, sablon: 'KUTU', kat: Number(bina.kat) || 1,
      yukseklik_m: yukseklik, parcalar: [{ d_poligon: halka, delik: null, yukseklik_m: yukseklik, cam: false }] },
    geometry: { type: 'Polygon', coordinates: [halka] },
  }
}

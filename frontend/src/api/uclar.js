// Backend uçları (adresler tek yerde). Her kampüs işi /api/kampusler/{kampus}/... altında (karar 10).
import { istek } from './istemci.js'

const k = (kampus) => `/api/kampusler/${encodeURIComponent(kampus)}`

export const uclar = {
  saglik: () => istek('/api/saglik'),
  kampusler: () => istek('/api/kampusler'),
  binalar: (kampus) => istek(`${k(kampus)}/binalar`),
  cihazlar: (kampus) => istek(`${k(kampus)}/cihazlar`),
  // hepsi=false: yalnız omurga (harita ve 3B bunları çizer); Mantıksal ekran hepsi=true ister (bina içi dahil)
  baglantilar: (kampus, hepsi = false) => istek(`${k(kampus)}/baglantilar${hepsi ? '?hepsi=true' : ''}`),
  // tek cihaz: liste kaydı + model + port doluluğu {kullanilan, kapasite, bos}
  cihazDetay: (kampus, kod) => istek(`${k(kampus)}/cihazlar/${encodeURIComponent(kod)}`),
  binaSekilleri: (kampus) => istek(`${k(kampus)}/bina-sekilleri`),
  // kampüs sınırı (GeoJSON Feature; ADR-034): yalnız OSM'den içe aktarılan kampüste var, diğerlerinde 404
  sinir: (kampus) => istek(`${k(kampus)}/sinir`),
  // 3B zemini (OSM yol, yeşil alan …; Seviye 2): yalnız zemini aktarılmış kampüste var, diğerlerinde 404
  zemin: (kampus) => istek(`${k(kampus)}/zemin`),
  uyarilar: (kampus) => istek(`${k(kampus)}/uyarilar`),
  // analiz panosu (P8a): bina başına 20:1 (eşik ve sıra backend'den) ve N-1 (tek switch arızası, en kötüden iyiye)
  analizKapasite: (kampus) => istek(`${k(kampus)}/analiz/kapasite`),
  analizYedeklilik: (kampus) => istek(`${k(kampus)}/analiz/yedeklilik`),
  // her modelde genel (bütün kampüsler) ve kullanim (bu kampüsteki cihaz sayısı); P7a
  katalogCihazlar: (kampus) => istek(`${k(kampus)}/katalog/cihazlar`),
  katalogKablolar: (kampus) => istek(`${k(kampus)}/katalog/kablolar`),
  // yalnız ekleme, bu kampüse özel (ADR-033); yanıt yazma yanıtı {kayit, hatalar, uyarilar, ozet}
  katalogModeliEkle: (kampus, veri) => istek(`${k(kampus)}/katalog/cihazlar`, { yontem: 'POST', veri }),

  // --- yazma (P3). Her yazma yanıtı {kayit, hatalar, uyarilar, ozet: {once, sonra}} ---
  cihazOneri: (kampus, bina, tur) =>
    istek(`${k(kampus)}/cihazlar/oneri?bina=${encodeURIComponent(bina)}&tur=${encodeURIComponent(tur)}`),
  cihazEkle: (kampus, veri) => istek(`${k(kampus)}/cihazlar`, { yontem: 'POST', veri }),
  cihazGuncelle: (kampus, kod, veri) => istek(`${k(kampus)}/cihazlar/${encodeURIComponent(kod)}`, { yontem: 'PATCH', veri }),
  // zincir=true: bağlantılarıyla birlikte sil (önce 409 + liste gelir, kullanıcı onaylarsa)
  cihazSil: (kampus, kod, zincir = false) =>
    istek(`${k(kampus)}/cihazlar/${encodeURIComponent(kod)}${zincir ? '?zincir=true' : ''}`, { yontem: 'DELETE' }),
  // kaynaktan kablo çekilebilecek cihazlar (yazmaz; ADR-028)
  baglantiAdaylari: (kampus, kaynak) => istek(`${k(kampus)}/baglantilar/adaylar?kaynak=${encodeURIComponent(kaynak)}`),
  baglantiEkle: (kampus, veri) => istek(`${k(kampus)}/baglantilar`, { yontem: 'POST', veri }),
  baglantiGuncelle: (kampus, kod, veri) => istek(`${k(kampus)}/baglantilar/${encodeURIComponent(kod)}`, { yontem: 'PATCH', veri }),
  baglantiSil: (kampus, kod) => istek(`${k(kampus)}/baglantilar/${encodeURIComponent(kod)}`, { yontem: 'DELETE' }),

  // --- bina (P5): ekle (haritaya tıklanan nokta), düzenle/taşı (PATCH enlem/boylam; şekil backend'de kayar, ADR-029), sil ---
  binaTurleri: () => istek('/api/bina-turleri'),
  binaEkle: (kampus, veri) => istek(`${k(kampus)}/binalar`, { yontem: 'POST', veri }),
  binaGuncelle: (kampus, kod, veri) => istek(`${k(kampus)}/binalar/${encodeURIComponent(kod)}`, { yontem: 'PATCH', veri }),
  // zincir=true: binanın cihaz ve bağlantılarıyla birlikte sil (önce 409 + liste gelir, kullanıcı onaylarsa)
  binaSil: (kampus, kod, zincir = false) =>
    istek(`${k(kampus)}/binalar/${encodeURIComponent(kod)}${zincir ? '?zincir=true' : ''}`, { yontem: 'DELETE' }),

  // bina eşleşmesi (ADR-038): 20 ağ binasının durumu ve aday binalar; karar: evet | haritada_yok | emin_degil | geri_al
  eslesme: (kampus) => istek(`${k(kampus)}/eslesme`),
  eslesmeKarari: (kampus, veri) => istek(`${k(kampus)}/eslesme`, { yontem: 'POST', veri }),

  senaryo: (kampus, arizali_cihazlar, kopan_baglantilar) =>
    istek(`${k(kampus)}/senaryo`, { yontem: 'POST', veri: { arizali_cihazlar, kopan_baglantilar } }),
}

// Üst çubuktaki sekmeler (docs/arayuz_tasarimi.md bölüm 2) ve henüz yapılmamış olanların geleceği parça.
// yol: adresteki ad (/:kampus/:yol). parca: hangi H3/H4 parçasında geldiği (arayuz_tasarimi.md bölüm 9).
export const SEKMELER = [
  { yol: 'mantiksal', ad: 'Mantıksal', parca: 'P2 (9 Aralık)' },
  { yol: 'harita', ad: 'Harita', hazir: true },
  { yol: '3b', ad: '3B', hazir: true },
  { yol: 'uyarilar', ad: 'Uyarılar', parca: 'P6 (12 Aralık)' },
  { yol: 'analiz', ad: 'Analiz', parca: 'P8 (14 Aralık)' },
  { yol: 'katalog', ad: 'Katalog', parca: 'P7 (13 Aralık)' },
  { yol: 'taslaklar', ad: 'Taslaklar', parca: 'H4 (17–23 Aralık)' },
]
export const VARSAYILAN_SEKME = '3b'   // danışmanın beklediği açılış görünümü (P1 öncesiyle aynı)

/**
 * "/" adresinde açılacak kampüs: en son açılan (tarayıcıda hatırlanan) listede hâlâ varsa o, yoksa listedeki ilk.
 * Neden? Geliştirme veritabanında birden fazla kampüs olabilir (ör. denemeler için açılmış kampüsler);
 * kullanıcı her açılışta kaldığı kampüse dönmeli.
 */
export function acilisKampusu(kampusler, sonKampus) {
  if (!kampusler.length) return null
  return kampusler.some((k) => k.kod === sonKampus) ? sonKampus : kampusler[0].kod
}

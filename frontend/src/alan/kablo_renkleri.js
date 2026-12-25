// Kablo görünümünün TEK sabit kaynağı (ADR-041, ADR-042): 2B Harita, 3B kemerler, 3B fiziksel güzergâh ve açıklama kutusu
// renk, kalınlık, opaklık ve akış değerlerini buradan okur. Saf veri + küçük seçiciler.
//
// Varsayılan görünümde bütün hatlar tek NÖTR renktir (renk bir şey söylemesi gerekince kullanılır). Bina seçilince onun
// hatları kablo TÜRÜ rengini alır: TIA-598 kılıf rengine göre tek modlu (OS2) sarı, OM3/OM4 turkuaz (docs/kaynaklar.md: FOA
// özeti; bina içi kablolar içindir, dış ortam kabloları genelde siyahtır: renk türü anlatır). Bakır için standart renk yoktur;
// gri tasarım varsayımıdır. Rol çizgiyle anlatılır: birincil düz, yedek kesikli. Onaltılık tonlar okunurluk için seçildi.

export const KILIF_RENGI = { 'tek-modlu': '#FFD21F', 'cok-modlu': '#19C3D1', bakir: '#9AA3AE', bilinmiyor: '#C4B5FD' }
export const NOTR_RENK = '#8FD0FF'         // koyu zemin (2B ve 3B gece): açık mavi
export const NOTR_RENK_GUNDUZ = '#1F6FB5'  // 3B gündüz: açık mavi, açık renk zeminde görünmezdi
export const KOPUK_RENGI = '#FF5D5D'
export const PARLAK_RENGI = '#E4F6FF'      // trafiği taşıyan yedek hat ve parlama
// Birincil ve yedeğin aynı yoldan geçtiği parça (gölge). Saydam değil, koyu/açık ton: saydam çizginin ek yerleri lekeleniyordu
export const ORTAK_KANAL_RENGI = { gece: '#8E1F2B', gunduz: '#F08C8C' }
export const KABLO_KENARI = '#1B2230'

export const HAT_OPAKLIK = { sonuk: 0.22, normal: 0.9, secili: 1, kopuk: 1, parlak: 1 }
export const YEDEK_OPAKLIK = 0.6           // yedek hat birincilden soluk (parlak ve kopuk hariç)

// 3B kemer (kalınlıklar piksel, uzunluklar metre)
export const KEMER = {
  yukselme: 0.24,          // tepe yüksekliği = iki çatı arası mesafe × bu oran
  yanaAcilma: 0.14,        // aynı iki bina arasındaki 2. hat, mesafenin bu oranı kadar yana açılır (üst üste binmesin)
  hale: 9,                 // parlamanın çizgi kenarından taşması, px
  haleGucu: { sonuk: 0.05, normal: 0.3, secili: 0.45, kopuk: 0.4, parlak: 0.4 },
  kesik: 26, bosluk: 18,
  // akış: ışık noktaları arası (m), hız (m/sn), güç (0: akış yok)
  akis: { aralik: 170, hiz: { normal: 45, secili: 60, parlak: 110 }, guc: { normal: 0.6, secili: 0.9, parlak: 1.2 } },
}

export const KILIF_NOTU = 'Renkler TIA-598 kılıf renk koduna göre; bakır rengi tasarım varsayımı.'
export const KEMER_NOTU = 'Kemer = mantıksal bağlantı, fiziksel güzergah seçince gösterilir; kalınlık = kapasite; renk = kablo türü (TIA-598).'
export const KILIF_ACIKLAMASI = [
  { cins: 'tek-modlu', ad: 'Tek modlu fiber OS2 (binalar arası)' },
  { cins: 'cok-modlu', ad: 'Çok modlu fiber OM4 (bina içi)' },
  { cins: 'bakir', ad: 'Bakır Cat6/Cat6A (AP)' },
]

/** Kablo türü adından cins. Örnek: kabloCinsi('Tek modlu fiber OS2 10G (binalar arası)') → 'tek-modlu' */
export function kabloCinsi(kabloTuru) {
  const ad = (kabloTuru ?? '').toLocaleLowerCase('tr-TR')
  return ad.includes('tek modlu') ? 'tek-modlu' : ad.includes('çok modlu') ? 'cok-modlu' : ad.includes('bakır') ? 'bakir' : 'bilinmiyor'
}

/** Kalınlık = kapasite: 40G kalın, 10G ince (px). */
export const hatKalinligi = (hizGbps) => ((hizGbps ?? 0) >= 40 ? 4.5 : 1.9)

/** Hattın rengi durumuna göre (durum: alan/kablo_yolu.js hatDurumu). gunduz: yalnız 3B'nin gündüz görünümü. */
export function hatRengi(hat, durum, gunduz = false) {
  if (durum === 'kopuk') return KOPUK_RENGI
  if (durum === 'secili') return KILIF_RENGI[kabloCinsi(hat.kablo_turu)]
  if (durum === 'parlak' && !gunduz) return PARLAK_RENGI
  return gunduz ? NOTR_RENK_GUNDUZ : NOTR_RENK
}

export const hatOpakligi = (hat, durum) => HAT_OPAKLIK[durum] * (hat.yedek && !['kopuk', 'parlak'].includes(durum) ? YEDEK_OPAKLIK : 1)

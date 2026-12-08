// Analiz panosunun saf çizim yardımcıları (H3 P8b). React yok; testleri alan/analiz.test.js.
//
// Hesap yok: oran, aşım, eşik, eşiğin dayanağı ve sıralama backend'den gelir (GET analiz/kapasite, analiz/yedeklilik;
// backend alan/analiz.py). Burada yalnız ÇİZİM: değerin piksele ölçeklenmesi (eksen üst sınırı, çubuk boyu, eşik
// çizgisinin yeri, eksen işaretleri) ve sayıların Türkçe yazımı. Sıra değiştirilmez: çubuklar backend'in sırasıyla çizilir.

const ondalik = new Intl.NumberFormat('tr-TR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })

/** Oran metni: 39.4 → "39,4". */
export const oranMetni = (x) => ondalik.format(x)

/**
 * Eksenin üst sınırı: en büyük oran ile eşikten büyüğünü aşan ilk adım katı (39,4 → 40; tam 20 → 25: en uzun çubuk ya da
 * eşik çizgisi grafiğin kenarına yapışmasın, değer etiketine yer kalsın).
 */
export function eksenUstu(oranlar, esik, adim = 5) {
  const enBuyuk = Math.max(esik ?? 0, ...oranlar, 0)
  return Math.floor(enBuyuk / adim) * adim + adim
}

// Varsayılan ölçüler (SVG viewBox birimi; SVG genişliğe göre ölçeklenir)
export const OLCU = { genislik: 1000, sol: 64, sag: 96, ust: 34, alt: 26, satir: 24, cubuk: 16 }

/**
 * Yatay çubuk grafiğinin düzeni. binalar: backend satırları [{bina, ad, oran, asim}] (sırası korunur), esik: sayı.
 * Dönüş: { genislik, yukseklik, ust (eksen üstü), x(v), esikX, tikler: [{deger, x}],
 *          cubuklar: [{...satir, y, boy, etiketX}] }
 * Örnek: oranlar [39,4; 1,2], eşik 20 → ust 40, eşik çizgisi çizim alanının tam ortasında.
 */
export function cubukDuzeni(binalar, esik, olcu = OLCU) {
  const satirlar = binalar ?? []
  const ust = eksenUstu(satirlar.map((b) => b.oran), esik)
  const cizim = olcu.genislik - olcu.sol - olcu.sag
  const x = (v) => olcu.sol + (Math.max(0, v) / ust) * cizim
  const tikler = []
  for (let d = 0; d <= ust + 1e-9; d += ust / 4) tikler.push({ deger: Math.round(d * 10) / 10, x: x(d) })
  const cubuklar = satirlar.map((b, i) => {
    const y = olcu.ust + i * olcu.satir + (olcu.satir - olcu.cubuk) / 2
    const boy = x(b.oran) - olcu.sol
    return { ...b, y, boy, etiketX: olcu.sol + boy + 6 }
  })
  return {
    genislik: olcu.genislik, yukseklik: olcu.ust + satirlar.length * olcu.satir + olcu.alt,
    ust, x, esikX: x(esik), tikler, cubuklar,
  }
}

/** Bina listesi metni: [] → "—"; ["AKM","ECZ"] → "AKM, ECZ". */
export const binaListesi = (liste) => (liste?.length ? liste.join(', ') : '—')

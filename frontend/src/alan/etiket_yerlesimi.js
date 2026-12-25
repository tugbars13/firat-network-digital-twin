// Bina etiketlerinin ekrandaki yerleşimi (ADR-043): 2B Harita ve 3B aynı kuralı kullanır. Saf: piksel alır, piksel verir.
//
// Üç kural: ağ binasının adı HER ZAMAN görünür (çakışırsa yukarı kayar); diğer adlı bina (ikincil) yalnız yakınlaşınca,
// küçük ve soluk görünür, yer yoksa gizlenir; "Adsız yapı"nın etiketi yoktur (listeye hiç girmez: alan/bina_adi.js).

export const IKINCIL_YAKINLIK_2B = 17       // Leaflet yakınlık düzeyi: bu düzeyden itibaren
export const IKINCIL_UZAKLIK_3B = 1700      // m: kameraya bundan yakın binalar (firat-osm: genel bakış ~2.500, bölge düğmeleri ~1.100–1.450)
export const IKINCIL_BOY = 0.75, IKINCIL_OPAKLIK = 0.7
const ARA = 2                               // etiketler arası boşluk, px

/**
 * adaylar: [{kod, x, y (kutunun ortası), genislik, yukseklik, mesafe, vurgulu, ikincil}] (px; mesafe: 3B'de m).
 * Çıktı: Map(kod → yukarı kayma, px; 0 = yerinde). Haritada olmayan kod gizlenir (yalnız ikincil gizlenebilir).
 * Sıra: vurgulu (seçili / üzerine gelinen) yerinde kalır; sonra ağ binaları ekranda alttan üste (alttaki yerinde kalır, üstteki
 * onun üstüne çıkar: her etiket kendi binasının yukarısındadır); en son ikinciller, yakından uzağa.
 */
export function etiketYerlesimi(adaylar) {
  const sinif = (e) => (e.vurgulu ? 0 : e.ikincil ? 2 : 1)
  const sira = [...adaylar].sort((a, b) => sinif(a) - sinif(b) || (sinif(a) === 2 ? a.mesafe - b.mesafe : b.y - a.y))
  const yerlesen = []
  const engel = (e, y) => yerlesen.find((o) => Math.abs(e.x - o.x) < (e.genislik + o.genislik) / 2 + ARA
    && Math.abs(y - o.y) < (e.yukseklik + o.yukseklik) / 2 + ARA - 0.01)
  const sonuc = new Map()
  for (const e of sira) {
    let y = e.y, o = engel(e, y)
    if (o && sinif(e) === 2) continue
    while (o) { y = o.y - (e.yukseklik + o.yukseklik) / 2 - ARA; o = engel(e, y) }        // hep yukarı: döngü biter
    yerlesen.push({ ...e, y })
    sonuc.set(e.kod, e.y - y)
  }
  return sonuc
}

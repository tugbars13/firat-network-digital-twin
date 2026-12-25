// Bina etiketlerinin ekrandaki yerleşimi (ADR-043): 2B Harita ve 3B aynı kuralı kullanır. Saf: piksel alır, piksel verir.
//
// Üç kural: akademik/idari ve kritik ağ binasının adı HER ZAMAN görünür (çakışırsa yukarı kayar); diğer adlı bina
// (ikincil: sosyal, teknik ya da ağ dışı; ADR-044) yalnız yakınlaşınca, küçük ve soluk görünür, yer yoksa gizlenir;
// "Adsız yapı"nın etiketi yoktur (listeye hiç girmez: alan/bina_adi.js).
import { kapsamdaMi } from './ag_kapsami.js'

export const IKINCIL_YAKINLIK_2B = 17       // Leaflet yakınlık düzeyi: bu düzeyden itibaren
export const IKINCIL_UZAKLIK_3B = 1700      // m: kameraya bundan yakın binalar (firat-osm: genel bakış ~2.500, bölge düğmeleri ~1.100–1.450)
export const IKINCIL_BOY = 0.75, IKINCIL_OPAKLIK = 0.7
const ARA = 2                               // etiketler arası ve ekran kenarına boşluk, px

/** Adı yalnız yakınlaşınca görünen bina mı? "Hizmet binası" kararını backend verir (alan/ag_profili.py).
 *  Örnek: ikincilMi({ag_kapsaminda: true, hizmet_binasi: true}) → true (Santral) */
export const ikincilMi = (bina) => !kapsamdaMi(bina) || !!bina.hizmet_binasi

const sigdir = (v, boy, sinir) => Math.max(boy / 2 + ARA, Math.min(sinir - boy / 2 - ARA, v))

/**
 * adaylar: [{kod, x, y (kutunun ortası), genislik, yukseklik, mesafe, vurgulu, ikincil}] (px; mesafe: 3B'de m).
 * ekran: {genislik, yukseklik} (px). Ortası ekranda olmayan etiket gizlenir; ortası ekranda olup kenardan taşan etiket
 * içeri çekilir: yarım ad görünmez.
 * Çıktı: Map(kod → {x: sağa, y: yukarı kayma, px; 0 = yerinde}). Haritada olmayan kod gizlenir.
 * Sıra: vurgulu (seçili / üzerine gelinen) yerinde kalır; sonra ağ binaları ekranda alttan üste (alttaki yerinde kalır, üstteki
 * onun üstüne çıkar: her etiket kendi binasının yukarısındadır); en son ikinciller, yakından uzağa.
 */
export function etiketYerlesimi(adaylar, ekran) {
  const sinif = (e) => (e.vurgulu ? 0 : e.ikincil ? 2 : 1)
  const sira = adaylar
    .filter((e) => e.x >= 0 && e.y >= 0 && e.x <= ekran.genislik && e.y <= ekran.yukseklik)
    .map((e) => ({ ...e, x0: e.x, y0: e.y, x: sigdir(e.x, e.genislik, ekran.genislik), y: sigdir(e.y, e.yukseklik, ekran.yukseklik) }))
    .sort((a, b) => sinif(a) - sinif(b) || (sinif(a) === 2 ? a.mesafe - b.mesafe : b.y - a.y))
  const yerlesen = []
  const engel = (e, y) => yerlesen.find((o) => Math.abs(e.x - o.x) < (e.genislik + o.genislik) / 2 + ARA
    && Math.abs(y - o.y) < (e.yukseklik + o.yukseklik) / 2 + ARA - 0.01)
  const sonuc = new Map()
  for (const e of sira) {
    let y = e.y, o = engel(e, y)
    if (o && sinif(e) === 2) continue
    while (o) { y = o.y - (e.yukseklik + o.yukseklik) / 2 - ARA; o = engel(e, y) }        // hep yukarı: döngü biter
    if (y < e.yukseklik / 2) continue                                                   // üstte yer kalmadı: yarım ad yerine hiç
    yerlesen.push({ ...e, y })
    sonuc.set(e.kod, { x: e.x - e.x0, y: e.y0 - y })
  }
  return sonuc
}

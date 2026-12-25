// Bina etiketleri (ADR-045): 2B Harita ve 3B aynı kuralı kullanır. Saf: piksel alır, görünecek kodları verir.
//
// Harita uygulamalarındaki gibi: her adın bir seviyesi var (backend: alan/ag_profili.py: etiket_seviyesi). Uzakta yalnız 1,
// yaklaştıkça 2 ve 3 görünür. Etiket binasının üstünde durur; orası doluysa altı, sağı, solu denenir. Dördü de doluysa gizlenir.

// Seviyenin göründüğü yakınlık (görsel tercih). 2B: Leaflet yakınlık düzeyi, bu düzeyden itibaren.
export const SEVIYE_YAKINLIK_2B = { 1: 0, 2: 16, 3: 17 }
// 3B: binanın kameraya uzaklığı ÷ "Tüm kampüs" bakışının uzaklığı bundan küçükse. Neden oran? Kampüslerin büyüklüğü farklı:
// metreyle ölçülünce Fırat'ın genel görünümü (1.743 m) firat-osm'nin bölge görünümünden (1.960 m) yakın çıkıyordu.
export const SEVIYE_ORAN_3B = { 1: Infinity, 2: 0.8, 3: 0.4 }
// Yazı boyu, px (2B ve 3B aynı). Kalınlık: seviye 1 yarı kalın, diğerleri orta.
export const SEVIYE_BOY = { 1: 14, 2: 11.5, 3: 11 }
const ARA = 3                               // iki etiket arasında kalması gereken boşluk, px

/** Binanın etiket seviyesi; alan yoksa (eski yanıt) 1. Örnek: seviyesi({etiket_seviyesi: 2}) → 2 */
export const seviyesi = (bina) => bina.etiket_seviyesi ?? 1

/** Etiketin binaya en çok bu kadar uzak durması için: binanın ekrandaki yarı boyu bu aralığa sıkıştırılır (px). */
export const binaPayi = (alan, pxMetre) => Math.min(14, Math.max(5, (Math.sqrt(alan) / 2) * pxMetre))

// Aday konumlar sırayla: üst, alt, sağ, sol → [etiketin ortası − çapa] (px, y aşağı)
const konumlar = (e) => [[0, -e.pay.ust - e.yukseklik / 2], [0, e.pay.alt + e.yukseklik / 2],
  [e.pay.yan + e.genislik / 2, 0], [-e.pay.yan - e.genislik / 2, 0]]

/**
 * adaylar: [{kod, x, y (çapa: binanın ekrandaki noktası, px), pay: {ust, alt, yan} (çapadan binanın kenarına, px), genislik,
 *   yukseklik, seviye, oncelik, alan (m², bina), secili}]; ekran: {genislik, yukseklik}.
 * Çıktı: Map(kod → [dx, dy]): görünecek etiketlerin ortası, çapaya göre. Haritada olmayan kod gizlenir.
 * Sıra: seçili, sonra küçük seviye, sonra küçük öncelik (çekirdek, dağıtım, diğer: backend), sonra büyük bina (eşitlikte kod:
 * sonuç hep aynı). Her biri ilk boş konuma yerleşir; kenardan taşan konum sayılmaz. Seçili hiç gizlenmez (yer yoksa üstte).
 */
export function gorunenEtiketler(adaylar, ekran) {
  const sira = [...adaylar].sort((a, b) => !!b.secili - !!a.secili || a.seviye - b.seviye || a.oncelik - b.oncelik
    || b.alan - a.alan || (a.kod < b.kod ? -1 : 1))
  const yerlesen = [], sonuc = new Map()
  for (const e of sira) {
    const bos = ([dx, dy]) => {
      const x = e.x + dx, y = e.y + dy
      return x >= e.genislik / 2 && y >= e.yukseklik / 2 && x <= ekran.genislik - e.genislik / 2 && y <= ekran.yukseklik - e.yukseklik / 2
        && !yerlesen.some((o) => Math.abs(x - o.x) < (e.genislik + o.genislik) / 2 + ARA && Math.abs(y - o.y) < (e.yukseklik + o.yukseklik) / 2 + ARA)
    }
    const adayKonumlar = konumlar(e)
    const k = adayKonumlar.find(bos) ?? (e.secili ? adayKonumlar[0] : null)
    if (!k) continue
    yerlesen.push({ ...e, x: e.x + k[0], y: e.y + k[1] })
    sonuc.set(e.kod, k)
  }
  return sonuc
}

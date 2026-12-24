// 3B gezinme kuralları (14 Aralık, ADR-037): harita standardı (Google Haritalar/Earth, Mapbox) ve 2B Harita (Leaflet)
// ile aynı davranış. Saf JS: three.js yok, sayılarla çalışır (Vitest ile sınanır). Kullanan: Sahne3B/HaritaKontrolleri.jsx.
//
// Koordinatlar: dünya [x, y, z], y yukarı; kuzey -z, doğu +x (Sahne3B'nin yerel metre düzeni).

export const EGIM_UST_DERECE = 75          // kamera dikeyden en çok 75° eğilir: ufka/yerin altına inmez
export const EN_YAKIN_M = 18               // bir binanın girişine kadar
export const KAYDIRMA_PAYI_M = 300         // kaydırma, binaların kapsadığı kutunun bu kadar dışına çıkamaz
export const SURUKLEME_ESIGI_PX = 5        // bundan çok kayan basış "tıklama" değil "sürükleme"dir (seçim yapmaz)

// Tekerlek normalizasyonu (Mapbox'ın yaklaşımı): olay piksel cinsinden deltaY'ye çevrilir, olay başına sınırlanır ve
// logaritmik yakınlaşma adımına dönüştürülür. Fare tekerleği bir "çentik"te ~100 px verir (Chrome/Safari 100–120,
// Firefox satır modunda 3 satır), trackpad ise saniyede onlarca küçük olay (1–10 px). İkisini aynı orana bağlamak
// trackpad'i yavaş ya da fareyi zıplayan yapardı; bu yüzden pinch (ctrlKey) ayrı ve daha hassas bir orana sahip.
export const SATIR_PX = 16
export const SAYFA_PX = 800
export const TEKERLEK_ORANI = 1 / 450      // fare/iki parmak kaydırma: 100 px ≈ %25 yakınlaşma
export const PINCH_ORANI = 1 / 100         // trackpad pinch (tarayıcı ctrlKey ile gönderir): küçük delta, hassas oran
export const OLAY_SINIRI_PX = 150          // tek olayda en çok bu kadar (hızlı tekerlek tek seferde sıçramasın)

/**
 * Wheel olayı → logaritmik yakınlaşma adımı (pozitif = uzaklaş, negatif = yakınlaş). Uygulanacak ölçek exp(adım).
 * Örnek: tekerlekAdimi({ deltaY: 100, deltaMode: 0 }) → 100/450 ≈ 0.222 (uzaklaş, mesafe × 1,25)
 *        tekerlekAdimi({ deltaY: -3, deltaMode: 1 }) → -48/450 (Firefox satır modu)
 *        tekerlekAdimi({ deltaY: -4, deltaMode: 0, ctrlKey: true }) → -0.04 (pinch ile yakınlaş)
 */
export function tekerlekAdimi({ deltaY = 0, deltaMode = 0, ctrlKey = false }) {
  const px = deltaY * (deltaMode === 1 ? SATIR_PX : deltaMode === 2 ? SAYFA_PX : 1)
  const sinirli = Math.max(-OLAY_SINIRI_PX, Math.min(OLAY_SINIRI_PX, px))
  return sinirli * (ctrlKey ? PINCH_ORANI : TEKERLEK_ORANI)
}

/**
 * Bekleyen yakınlaşmanın bu karede uygulanacak kısmı (yumuşatma). Sabit oranlı üstel yaklaşma: kare hızından
 * bağımsız (dt saniye), ~150 ms'de %90'ı uygulanır. Küçük artık sıfırlanır ki sonsuza dek sürmesin.
 * Örnek: yumusakAdim(0.2, 1/60) → ~0.044; yumusakAdim(1e-5, 1/60) → 1e-5 (hepsi)
 */
export function yumusakAdim(bekleyen, dt, hiz = 15) {
  if (Math.abs(bekleyen) < 1e-4) return bekleyen
  return bekleyen * (1 - Math.exp(-hiz * Math.max(0, Math.min(dt, 0.1))))
}

/**
 * Ölçeği mesafe sınırına göre kırpar: mesafe × ölçek [enYakin, enUzak] içinde kalır.
 * Örnek: sinirliOlcek(100, 0.1, 18, 2000) → 0.18
 */
export function sinirliOlcek(mesafe, olcek, enYakin, enUzak) {
  if (mesafe <= 0) return 1
  return Math.max(enYakin / mesafe, Math.min(enUzak / mesafe, olcek))
}

/**
 * İmlece doğru yakınlaşma: kamera ve bakış noktası, imlecin işaret ettiği yer noktasına göre aynı oranda ölçeklenir.
 * İmlecin altındaki nokta ekranda yerinde kalır (Google Haritalar davranışı). olcek < 1 yakınlaş, > 1 uzaklaş.
 * Örnek: noktayaYakinlas([0,100,100], [0,0,0], [50,0,0], 0.5) → { kamera: [25,50,50], hedef: [25,0,0] }
 */
export function noktayaYakinlas(kamera, hedef, nokta, olcek) {
  const olc = (p) => p.map((v, i) => nokta[i] + (v - nokta[i]) * olcek)
  return { kamera: olc(kamera), hedef: olc(hedef) }
}

/**
 * Bakış noktasını kampüs kutusuna sınırlar; kameranın ne kadar kayacağını da döndürür (kamera aynı miktar kayar,
 * açı değişmez). kutu: { minX, maxX, minZ, maxZ } dünya.
 * Örnek: hedefiSinirla([500, 0, 0], { minX: -100, maxX: 100, minZ: -100, maxZ: 100 }) → { hedef: [100,0,0], kayma: [-400,0,0] }
 */
export function hedefiSinirla(hedef, kutu) {
  const x = Math.max(kutu.minX, Math.min(kutu.maxX, hedef[0]))
  const z = Math.max(kutu.minZ, Math.min(kutu.maxZ, hedef[2]))
  return { hedef: [x, hedef[1], z], kayma: [x - hedef[0], 0, z - hedef[2]] }
}

/** Binaların dünya kutusu {minX, maxX, minZ, maxZ} + her yönde pay → kaydırma kutusu. */
export function kaydirmaKutusu({ minX, maxX, minZ, maxZ }, pay = KAYDIRMA_PAYI_M) {
  return { minX: minX - pay, maxX: maxX + pay, minZ: minZ - pay, maxZ: maxZ + pay }
}

/**
 * Pusula açısı (derece, saat yönünde): ekranın yukarısı ile kuzey arasındaki açı. 0 = kuzey yukarıda.
 * Kamera bakış noktasının güneyindeyse (+z) kuzeye bakar → 0; doğusundaysa (+x) batıya bakar, kuzey sağda → 90.
 * Örnek: pusulaAcisi([0, 50, 100], [0, 0, 0]) → 0; pusulaAcisi([100, 50, 0], [0, 0, 0]) → 90
 */
export function pusulaAcisi(kamera, hedef) {
  const d = Math.atan2(kamera[0] - hedef[0], kamera[2] - hedef[2]) * 180 / Math.PI
  return ((d % 360) + 360) % 360
}

/**
 * Kuzeye dönük kamera konumu: aynı bakış noktası, aynı mesafe ve eğim; kamera bakış noktasının güneyine geçer.
 * Örnek: kuzeyeDonuk([100, 50, 0], [0, 0, 0]) → [0, 50, 100]
 */
export function kuzeyeDonuk(kamera, hedef) {
  const yatay = Math.hypot(kamera[0] - hedef[0], kamera[2] - hedef[2])
  return [hedef[0], kamera[1], hedef[2] + yatay]
}

/** Sürükleme mi, tıklama mı? (R3F tıklamayı sürüklemeden sonra da gönderir; e.delta piksel cinsinden yoldur.) */
export const surukleme = (delta) => (delta ?? 0) > SURUKLEME_ESIGI_PX

// İlk açılış ipucu: kapatıldığı tarayıcıda hatırlanır. localStorage kapalı/yasak olabilir (gizli pencere, iframe):
// hata ipucunu bozmamalı, yalnız hatırlanmaz.
export const IPUCU_ANAHTARI = 'sahne3b-gezinme-ipucu-kapali'
export function ipucuKapaliMi(depo = globalThis.localStorage) {
  try { return depo?.getItem(IPUCU_ANAHTARI) === '1' } catch { return false }
}
export function ipucuKapat(depo = globalThis.localStorage) {
  try { depo?.setItem(IPUCU_ANAHTARI, '1') } catch { /* hatırlanmaz; ipucu yine kapanır */ }
}

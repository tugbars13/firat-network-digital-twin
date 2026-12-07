// Backend ile konuşan TEK yer (backend'deki depo/ katmanının karşılığı, ADR-026).
// Bütün istekler `istek` fonksiyonundan geçer; hata olursa ApiHatasi fırlatılır.
//
// Neden tek hata sınıfı? Backend her hatada aynı gövdeyi döner: {detail, hatalar, ayrinti} (HataYaniti,
// ADR-018). Arayüz bu üç alanı ve durum kodunu kaybetmeden taşımalı: 409'daki "silinecekler" listesi
// (ayrinti) onay penceresini, hatalar[] kural bulgularını, 503'teki detail çözüm mesajını verir.
// Gösterime çevirme işi saf alan/hata_esleme.js'tedir (birim testli).

export class ApiHatasi extends Error {
  /**
   * @param {number|null} durum  HTTP durum kodu; null = backend'e hiç ulaşılamadı (ağ hatası)
   * @param {string} mesaj       backend'in detail'i ya da üretilmiş açıklama
   * @param {object} govde       {hatalar: [...], ayrinti: {...}} (yoksa boş)
   */
  constructor(durum, mesaj, govde = {}) {
    super(mesaj)
    this.name = 'ApiHatasi'
    this.durum = durum
    this.hatalar = Array.isArray(govde.hatalar) ? govde.hatalar : []
    this.ayrinti = govde.ayrinti && typeof govde.ayrinti === 'object' ? govde.ayrinti : {}
    // 422 (pydantic): detail bir listedir [{loc, msg, type}]; forma alan adıyla yazmak için saklanır
    this.alanHatalari = Array.isArray(govde.detail) ? govde.detail : []
  }
}

async function govdeyiOku(r) {
  try { return await r.json() } catch { return null }   // gövde JSON değilse
}

/**
 * fetch sarmalayıcı. yontem: GET/POST/PATCH/DELETE; veri verilirse JSON gövde olarak gider.
 * Başarılı yanıtın gövdesini döner (JSON yoksa null).
 */
export async function istek(url, { yontem = 'GET', veri } = {}) {
  let r
  try {
    r = await fetch(url, {
      method: yontem,
      headers: veri === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: veri === undefined ? undefined : JSON.stringify(veri),
    })
  } catch {
    throw new ApiHatasi(null, 'Backend\'e ulaşılamadı. Başka bir terminalde "uvicorn backend.app.main:app --reload" çalışıyor mu?')
  }
  const govde = await govdeyiOku(r)
  if (!r.ok) {
    const mesaj = typeof govde?.detail === 'string' ? govde.detail
      : Array.isArray(govde?.detail) ? 'İstekteki bazı alanlar geçersiz'
      : `${url}: ${r.status}`
    throw new ApiHatasi(r.status, mesaj, govde ?? {})
  }
  return govde
}

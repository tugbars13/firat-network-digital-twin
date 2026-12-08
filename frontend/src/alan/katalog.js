// Katalog ekranının saf yardımcıları (H3 P7b). React yok; testleri alan/katalog.test.js.
//
// Kural yok: hangi modelin geçerli olduğu (tür listede, port ve hız pozitif, fiyat ≥ 0, aynı ad yok) backend'de
// (alan/katalog.py, ADR-033). Kullanım sayısı da backend'den gelir (GET katalog/cihazlar → kullanim). Burada yalnız
// gösterim: türe göre gruplama, port/hız/fiyat metinleri ve formdaki metinlerin istek gövdesine çevrilmesi.

// Katman sırası: çekirdekten AP'ye (Mantıksal ekrandaki yukarıdan aşağı sıra)
export const TUR_SIRASI = ['CORE', 'DISTRIBUTION', 'ACCESS', 'SERVER_SWITCH', 'AP']

// Fiyatların ve azami uzunlukların dayanağı: her yerde aynı metin (değişmez kural 2)
export const FIYAT_NOTU = 'tasarım varsayımı (Kasım 2026)'

const sayiBicimi = new Intl.NumberFormat('tr-TR', { maximumFractionDigits: 2 })

/** Hız: 1 → "1G", 2.5 → "2,5G", 0.1 → "100M". */
export function hizMetni(gbps) {
  if (gbps == null) return '—'
  return gbps < 1 ? `${sayiBicimi.format(gbps * 1000)}M` : `${sayiBicimi.format(gbps)}G`
}

/** Port özeti: "48 × 1G + 4 × 10G uplink"; erişim portu olmayan AP: "1 × 1G uplink". */
export function portOzeti(m) {
  const parcalar = []
  if (m.port_sayisi > 0) parcalar.push(`${m.port_sayisi} × ${hizMetni(m.port_hizi_gbps)}`)
  if (m.uplink_sayisi > 0) parcalar.push(`${m.uplink_sayisi} × ${hizMetni(m.uplink_hizi_gbps)} uplink`)
  return parcalar.join(' + ') || '—'
}

/** TL: 60000 → "60.000 TL"; boşsa "—". */
export function tlMetni(tl) {
  return tl == null ? '—' : `${sayiBicimi.format(tl)} TL`
}

/** Metre: 10000 → "10.000 m"; boşsa "—" (sınır bilinmiyor). */
export function metreMetni(m) {
  return m == null ? '—' : `${sayiBicimi.format(m)} m`
}

/**
 * Türe göre gruplar: [{tur, modeller}], TUR_SIRASI ile; bilinmeyen tür (ileride eklenirse) sona, geldiği sırayla.
 * Grup içinde backend sırası korunur (kimlik sırası: türün ilk modeli varsayılandır, en üstte durur).
 */
export function katalogGruplari(modeller) {
  const gruplar = new Map()
  for (const m of modeller ?? []) {
    if (!gruplar.has(m.tur)) gruplar.set(m.tur, [])
    gruplar.get(m.tur).push(m)
  }
  const sira = (t) => { const i = TUR_SIRASI.indexOf(t); return i < 0 ? TUR_SIRASI.length : i }
  return [...gruplar.entries()]
    .map(([tur, ms], gelis) => ({ tur, modeller: ms, gelis }))
    .sort((a, b) => sira(a.tur) - sira(b.tur) || a.gelis - b.gelis)
    .map(({ tur, modeller: ms }) => ({ tur, modeller: ms }))
}

export const BOS_MODEL_FORMU = {
  model: '', tur: 'ACCESS', port_sayisi: '', port_hizi_gbps: '', uplink_sayisi: '', uplink_hizi_gbps: '', birim_fiyat: '',
}
const SAYI_ALANLARI = ['port_sayisi', 'port_hizi_gbps', 'uplink_sayisi', 'uplink_hizi_gbps', 'birim_fiyat']

/**
 * Form → POST gövdesi. Değer DENETLENMEZ (kural backend'de); yalnız biçim: boş alan hiç gönderilmez (backend
 * "Zorunlu alan" ya da kural bulgusu döner), sayı metni sayıya çevrilir ("2,5" → 2.5). Sayıya çevrilemeyen metin
 * olduğu gibi gider: backend "Sayı olmalı" der.
 */
export function yeniModelGovdesi(f) {
  const govde = { model: f.model, tur: f.tur }
  for (const a of SAYI_ALANLARI) {
    const ham = String(f[a] ?? '').trim()
    if (ham === '') continue
    const n = Number(ham.replace(',', '.'))
    govde[a] = Number.isFinite(n) ? n : ham
  }
  return govde
}

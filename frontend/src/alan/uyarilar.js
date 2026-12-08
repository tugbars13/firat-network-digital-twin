// Uyarılar ekranının saf yardımcıları (H3 P6b). React yok; testleri alan/uyarilar.test.js.
//
// Kural yok: bulgular, önemleri (seviye), açıklamaları (mesaj) ve "Nasıl düzeltirim?" ipuçları backend'den gelir
// ve kuralların Türkçe adları (GET /uyarilar, alan/kurallar.py). Burada yalnız gösterim için düzenleme yapılır: öğenin türü ve binası (listelerde
// arama), gruplama, filtre ve "Göster" adresi. Yeni bir kural eklenince bu dosyaya dokunmadan listede görünür.

export const SEVIYELER = [
  { kod: 'GECERSIZ', ad: 'Geçersiz', aciklama: 'Kayıt kendi başına geçersiz (yazmada 422)' },
  { kod: 'CAKISMA', ad: 'Çakışma', aciklama: 'Kayıt mevcut durumla çakışıyor (yazmada 409)' },
  { kod: 'UYARI', ad: 'Uyarı', aciklama: 'Kayıt geçerli, tasarım iyileştirilebilir' },
]
export const seviyeAdi = (kod) => SEVIYELER.find((s) => s.kod === kod)?.ad ?? kod

// Grup başlığı kuralın Türkçe adıdır (yanıttaki kural_adi; backend'de her kural kendi adını taşır, P6b).
// Ad gelmezse (eski yanıt) kod gösterilir.
export const kuralAdi = (u) => u.kural_adi || u.kural

/**
 * Her bulguya öğenin türünü ('bina' | 'cihaz' | 'baglanti' | null) ve binasını ekler. Bulgu yalnız kodu verir
 * (oge); tür, kodun hangi listede olduğuna bakılarak bulunur. Bağlantının binası kaynak cihazının binasıdır
 * (alan/secim.js: seciliBinasi ile aynı tanım). Bilinmeyen kodda tür ve bina null olur ("Göster" kapalı).
 */
export function uyariSatirlari(uyarilar, binalar, cihazlar, baglantilar = []) {
  const binaKodlari = new Set(binalar.map((b) => b.kod))
  const cihazBinasi = new Map(cihazlar.map((c) => [c.kod, c.bina]))
  const hatKaynagi = new Map((baglantilar ?? []).map((l) => [l.kod, l.kaynak]))
  return uyarilar.map((u, sira) => {
    const kod = u.oge
    let tur = null
    let bina = null
    if (kod && binaKodlari.has(kod)) { tur = 'bina'; bina = kod }
    else if (kod && cihazBinasi.has(kod)) { tur = 'cihaz'; bina = cihazBinasi.get(kod) ?? null }
    else if (kod && hatKaynagi.has(kod)) { tur = 'baglanti'; bina = cihazBinasi.get(hatKaynagi.get(kod)) ?? null }
    return { ...u, tur, bina, anahtar: `${u.kural}|${kod ?? ''}|${sira}` }
  })
}

export const BOS_FILTRE = { kural: '', bina: '', seviye: '', arama: '' }
export const filtreVarMi = (f) => Object.values(f).some((v) => v !== '')

/** Filtre: kural, bina, seviye tam eşleşme; arama öğe kodunda ve binasında (büyük/küçük harf duyarsız) geçer. */
export function filtrele(satirlar, f) {
  const arama = f.arama.trim().toLocaleUpperCase('tr')
  return satirlar.filter((u) => (!f.kural || u.kural === f.kural)
    && (!f.bina || u.bina === f.bina)
    && (!f.seviye || u.seviye === f.seviye)
    && (!arama || (u.oge ?? '').toLocaleUpperCase('tr').includes(arama) || (u.bina ?? '').toLocaleUpperCase('tr').includes(arama)))
}

/**
 * Kurala göre gruplar: [{kural, ad, seviye, ipucu, uyarilar}]. Sıra backend'in sırasıdır (önce GECERSIZ, sonra
 * CAKISMA, sonra UYARI; her biri kural sırasıyla), yani en ciddi grup en üstte.
 */
export function grupla(satirlar) {
  const gruplar = new Map()
  for (const u of satirlar) {
    if (!gruplar.has(u.kural)) gruplar.set(u.kural, { kural: u.kural, ad: kuralAdi(u), seviye: u.seviye, uyarilar: [] })
    gruplar.get(u.kural).uyarilar.push(u)
  }
  return [...gruplar.values()]
}

/** Filtre seçenekleri: listede geçen kurallar (sayısıyla, backend sırasıyla) ve binalar (alfabetik). */
export function secenekler(satirlar) {
  const kurallar = grupla(satirlar).map((g) => ({ kod: g.kural, ad: g.ad, sayi: g.uyarilar.length }))
  const binalar = [...new Set(satirlar.map((u) => u.bina).filter(Boolean))].sort((a, b) => a.localeCompare(b, 'tr'))
  const seviyeler = SEVIYELER.filter((s) => satirlar.some((u) => u.seviye === s.kod))
  return { kurallar, binalar, seviyeler }
}

/**
 * "Göster" adresi: cihaz ve kablo Mantıksal ekranda, bina Harita'da seçili açılır (seçim adresle taşınır,
 * ADR-026 K6). Tür bilinmiyorsa null.
 */
export function gosterAdresi(kampus, satir) {
  if (!satir.tur || !satir.oge) return null
  const sekme = satir.tur === 'bina' ? 'harita' : 'mantiksal'
  return `/${kampus}/${sekme}?secili=${encodeURIComponent(satir.oge)}`
}

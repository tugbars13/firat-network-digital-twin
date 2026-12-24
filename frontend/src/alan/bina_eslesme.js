// Bina eşleşmesi onay ekranının saf kuralları (ADR-038). Aday önerisi ve kayıt backend'dedir (alan/bina_eslesme.py).

/** Sorulacak sıradaki ağ binası: listedeki ilk "bekliyor"; hepsine karar verildiyse null. */
export function siradaki(binalar) {
  return binalar.find((b) => b.durum === 'bekliyor') ?? null
}

/** "8 / 20": karar verilen / toplam. */
export const ilerlemeMetni = (durum) => `${durum.karar_verilen} / ${durum.toplam}`

/** Önerinin gerekçesi, kullanıcının diliyle. */
export function adayGerekcesi(aday) {
  if (aday.neden === 'ad') return `Haritadaki adı: “${aday.ad}”`
  const yer = aday.mesafe_m === 0 ? 'eski konum bu binanın içinde' : `eski konuma ${aday.mesafe_m} m`
  return aday.ad === 'Adsız yapı' ? `Yalnız konuma göre öneri: ${yer}` : `Haritadaki adı: “${aday.ad}”; ${yer}`
}

/**
 * Basılan tuşun anlamı: 'evet' (Enter), 'hayir' (Backspace) ya da null. Tuş basılı tutulunca (tekrar) yok sayılır: yoksa
 * Enter'a uzun basmak birkaç binayı birden onaylardı. Odak bir düğme ya da alandaysa tuş onundur.
 */
export function tusKarari({ key, repeat, target }, adayVar) {
  if (!adayVar || repeat || /^(BUTTON|INPUT|SELECT|TEXTAREA|A)$/.test(target?.tagName ?? '')) return null
  return { Enter: 'evet', Backspace: 'hayir' }[key] ?? null
}

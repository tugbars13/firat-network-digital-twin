// Arıza simülasyonunun durumu (saf indirgeyici: durum + eylem → yeni durum).
// Simülasyon gerçek veriyi DEĞİŞTİRMEZ: yalnız "hangi cihazlar arızalı, hangi kablolar kopuk" listesini
// tutar; etkisini backend POST /senaryo hesaplar (alan/graf.py: Ctx.impact, doğrulayıcıyla aynı hesap).
// Neden indirgeyici (useReducer)? Durum değişikliklerinin hepsi tek yerde ve test edilebilir (ADR-026 K5).

export const BOS_SIMULASYON = { arizali: [], kopan: [] }

const degistir = (liste, kod) => (liste.includes(kod) ? liste.filter((x) => x !== kod) : [...liste, kod])

export function simulasyonIndirgeyici(durum, eylem) {
  switch (eylem.tur) {
    case 'cihaz':     return { ...durum, arizali: degistir(durum.arizali, eylem.kod) }
    case 'hat':       return { ...durum, kopan: degistir(durum.kopan, eylem.kod) }
    case 'senaryo':   return { arizali: [...eylem.cihaz], kopan: [...eylem.hat] }
    case 'sifirla':   return BOS_SIMULASYON
    default:          return durum
  }
}

/** Bina durumunu senaryo sonucundan okur; sonuç yoksa 'ayakta'. */
export const binaDurumu = (sonuc, kod) => sonuc?.bina_durumu?.[kod] ?? 'ayakta'

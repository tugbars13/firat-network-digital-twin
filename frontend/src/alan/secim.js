// Seçimin görünümler arasında taşınması. Adresteki ?secili=KOD bir bina, cihaz ya da bağlantı kodu olabilir
// (Mantıksal ekran üçünü de seçer); Harita ve 3B yalnız bina gösterir.

/**
 * Seçili kodun binası: bina kodu → kendisi; cihaz → cihazın binası; bağlantı → kaynak cihazın binası; yoksa null.
 * baglantilar verilmeyebilir (Harita/3B bütün bağlantıları indirmez): o zaman bağlantı kodu null'a düşer.
 */
export function seciliBinasi(kod, binalar, cihazlar, baglantilar = []) {
  if (!kod) return null
  if (binalar.some((b) => b.kod === kod)) return kod
  const cihaz = cihazlar.find((c) => c.kod === kod)
  if (cihaz) return cihaz.bina
  const hat = (baglantilar ?? []).find((l) => l.kod === kod)
  return hat ? cihazlar.find((c) => c.kod === hat.kaynak)?.bina ?? null : null
}

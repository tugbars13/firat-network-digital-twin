// İşletim sistemindeki "hareketi azalt" tercihi (prefers-reduced-motion). 3B animasyonları CSS'ten yönetilemediği için
// JS'te okunur: açıksa kablodaki ışık akmaz, parlama sabittir, kamera uçmadan yerine geçer. Tercih değişince güncellenir.
import { useSyncExternalStore } from 'react'

const sorgu = () => globalThis.matchMedia?.('(prefers-reduced-motion: reduce)')
const abone = (haber) => {
  const m = sorgu()
  m?.addEventListener?.('change', haber)
  return () => m?.removeEventListener?.('change', haber)
}
export const useAzHareket = () => useSyncExternalStore(abone, () => !!sorgu()?.matches)

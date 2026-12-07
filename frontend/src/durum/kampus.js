// Adresten okunan arayüz durumu (react-router, ADR-026 K6): /:kampus/:sekme?secili=KOD
// Neden adreste? Sayfa yenilenince ya da bağlantı paylaşılınca aynı kampüs, sekme ve seçili öğe açılır.
import { useCallback, useEffect } from 'react'
import { useParams, useSearchParams } from 'react-router'

const SON_KAMPUS = 'son-kampus'

// Tarayıcı deposu yalnız kolaylık içindir (son açılan kampüs); erişilemezse (gizli pencere) sessizce geçilir.
export function sonKampusuOku() {
  try { return localStorage.getItem(SON_KAMPUS) } catch { return null }
}

/** Adresteki kampüs kodu; açılan kampüs bir sonraki "/" açılışı için hatırlanır. */
export function useKampus() {
  const { kampus } = useParams()
  useEffect(() => {
    try { if (kampus) localStorage.setItem(SON_KAMPUS, kampus) } catch { /* depo kapalı */ }
  }, [kampus])
  return kampus
}

/** Seçili öğe (bina kodu; P2'den itibaren cihaz/kablo da). [secili, sec]; sec(null) seçimi kaldırır. */
export function useSecili() {
  const [parametreler, ayarla] = useSearchParams()
  const secili = parametreler.get('secili')
  const sec = useCallback((kod) => {
    ayarla((p) => {
      const yeni = new URLSearchParams(p)
      if (kod) yeni.set('secili', kod); else yeni.delete('secili')
      return yeni
    }, { replace: true })   // her tıklama tarayıcı geçmişine ayrı adım olarak yazılmasın
  }, [ayarla])
  return [secili, sec]
}

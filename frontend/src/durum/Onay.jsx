// Onay penceresi (H2-K15 / karar 7): bağlı kayıtları olan bir şey silinirken backend önce 409 + liste döner;
// kullanıcı listeyi görüp onaylarsa aynı istek ?zincir=true ile tekrarlanır.
// onayIste(gosterim) → Promise<boolean>: pencereyi açar, kullanıcının cevabını bekler. Bir seferde tek pencere.
import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react'
import OnayPenceresi from '../bilesenler/OnayPenceresi.jsx'

const OnayBaglami = createContext(null)

export function OnaySaglayici({ children }) {
  const [acik, setAcik] = useState(null)
  const cozucu = useRef(null)
  const onayIste = useCallback((gosterim) => new Promise((coz) => {
    cozucu.current?.(false)                      // önceki pencere cevapsız kaldıysa "vazgeç" sayılır
    cozucu.current = coz
    setAcik(gosterim)
  }), [])
  const cevapla = useCallback((evet) => { cozucu.current?.(evet); cozucu.current = null; setAcik(null) }, [])
  const deger = useMemo(() => ({ onayIste }), [onayIste])
  return (
    <OnayBaglami.Provider value={deger}>
      {children}
      {acik && <OnayPenceresi {...acik} onEvet={() => cevapla(true)} onHayir={() => cevapla(false)} />}
    </OnayBaglami.Provider>
  )
}

export function useOnay() {
  const d = useContext(OnayBaglami)
  if (!d) throw new Error('useOnay, OnaySaglayici içinde kullanılmalı')
  return d
}

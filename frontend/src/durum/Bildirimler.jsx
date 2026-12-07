// Köşede kısa bildirimler (ör. "Kaydedildi", yeni uyarılar, 409/422 mesajları). Context ile her yerden çağrılır.
import { createContext, useCallback, useContext, useMemo, useState } from 'react'

const BildirimBaglami = createContext(null)
const SURE_MS = 7000
let sayac = 0

export function BildirimSaglayici({ children }) {
  const [liste, setListe] = useState([])
  const kapat = useCallback((id) => setListe((l) => l.filter((b) => b.id !== id)), [])
  // b: {seviye: 'basari'|'uyari'|'hata', baslik, mesaj, ayrintilar?}
  const bildir = useCallback((b) => {
    const id = ++sayac
    setListe((l) => [...l.slice(-3), { ...b, id }])       // en fazla 4 bildirim üst üste
    setTimeout(() => kapat(id), SURE_MS)
  }, [kapat])
  const deger = useMemo(() => ({ liste, bildir, kapat }), [liste, bildir, kapat])
  return <BildirimBaglami.Provider value={deger}>{children}</BildirimBaglami.Provider>
}

export function useBildirim() {
  const d = useContext(BildirimBaglami)
  if (!d) throw new Error('useBildirim, BildirimSaglayici içinde kullanılmalı')
  return d
}

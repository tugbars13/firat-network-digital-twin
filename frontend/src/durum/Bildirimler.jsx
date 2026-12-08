// Kısa bildirimler (görünümün üst ortasında, P6b) (ör. "Kaydedildi", yeni uyarılar, 409/422 mesajları). Context ile her yerden çağrılır.
import { createContext, useCallback, useContext, useMemo, useState } from 'react'
import { bildirimSuresi } from '../alan/bildirim_suresi.js'

const BildirimBaglami = createContext(null)
let sayac = 0

export function BildirimSaglayici({ children }) {
  const [liste, setListe] = useState([])
  const kapat = useCallback((id) => setListe((l) => l.filter((b) => b.id !== id)), [])
  // b: {seviye: 'basari'|'uyari'|'hata', baslik, mesaj, ayrintilar?}. Dönüş: bildirimin kimliği (kapat(id) için;
  // durum/yazma.js bir formun eski hata bildirimini başarıda bununla kapatır)
  const bildir = useCallback((b) => {
    const id = ++sayac
    setListe((l) => [...l.slice(-3), { ...b, id }])       // en fazla 4 bildirim üst üste
    setTimeout(() => kapat(id), bildirimSuresi(b))          // başarı 4 sn, uyarı listesi 8 sn, diğer 7 sn
    return id
  }, [kapat])
  const deger = useMemo(() => ({ liste, bildir, kapat }), [liste, bildir, kapat])
  return <BildirimBaglami.Provider value={deger}>{children}</BildirimBaglami.Provider>
}

export function useBildirim() {
  const d = useContext(BildirimBaglami)
  if (!d) throw new Error('useBildirim, BildirimSaglayici içinde kullanılmalı')
  return d
}

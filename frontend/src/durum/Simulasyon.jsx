// Arıza simülasyonunun ortak durumu (Context + useReducer, ADR-026 K5).
// Neden ortak? Aynı simülasyon Harita, 3B ve (P2'den itibaren) Mantıksal ekranda aynı anda görünmeli;
// sekme değişince kaybolmamalı. Kampüs değişince sıfırlanır.
import { createContext, useCallback, useContext, useEffect, useMemo, useReducer } from 'react'
import { useSenaryo } from '../api/sorgular.js'
import { BOS_SIMULASYON, binaDurumu, simulasyonIndirgeyici } from '../alan/simulasyon.js'
import { useKampus } from './kampus.js'

const SimulasyonBaglami = createContext(null)

export function SimulasyonSaglayici({ children }) {
  const kampus = useKampus()
  const [durum, gonder] = useReducer(simulasyonIndirgeyici, BOS_SIMULASYON)
  useEffect(() => { gonder({ tur: 'sifirla' }) }, [kampus])

  // yerTutucu: sonuç önceki isteğinki (yeni sonuç gelene kadar ekranda kalır); bildirim kararı bunu ayırt eder
  const { data: sonuc, error: hata, isPlaceholderData: yerTutucu } = useSenaryo(kampus, durum.arizali, durum.kopan)
  // useCallback: 3B bina geometrisi bu fonksiyona bağlı; kararsız referans her çizimde yeniden hesap yaptırırdı
  const binaDurumuFn = useCallback((kod) => binaDurumu(sonuc, kod), [sonuc])

  const deger = useMemo(() => ({
    ...durum, sonuc, hata, yerTutucu,
    binaDurumu: binaDurumuFn,
    cihazDegistir: (kod) => gonder({ tur: 'cihaz', kod }),
    hatDegistir: (kod) => gonder({ tur: 'hat', kod }),
    senaryoUygula: (s) => gonder({ tur: 'senaryo', cihaz: s.cihaz, hat: s.hat }),
    sifirla: () => gonder({ tur: 'sifirla' }),
  }), [durum, sonuc, hata, yerTutucu, binaDurumuFn])

  return <SimulasyonBaglami.Provider value={deger}>{children}</SimulasyonBaglami.Provider>
}

export function useSimulasyon() {
  const d = useContext(SimulasyonBaglami)
  if (!d) throw new Error('useSimulasyon, SimulasyonSaglayici içinde kullanılmalı')
  return d
}

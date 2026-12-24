// Sunucu verisi kancaları (TanStack Query, ADR-026 K4).
//
// Neden Query? Her veri bir "anahtar"la önbelleğe alınır: ['kampus', 'firat', 'binalar'] gibi. Bir yazma
// (P3'ten itibaren) başarılı olunca o kampüsün anahtarları geçersiz kılınır ve ekranlar kendiliğinden
// yeniden çeker. Bu, backend'deki "yazınca önbelleği temizle" ilkesinin arayüzdeki karşılığıdır;
// sağlık sayaçları da böylece her yazmadan sonra güncellenir.
import { QueryClient, useQuery } from '@tanstack/react-query'
import { uclar } from './uclar.js'
import { yazilabilirMi } from '../alan/hata_esleme.js'

export function sorguIstemcisiKur() {
  return new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 30_000,             // veri yalnız yazmayla değişir; 30 sn içinde tekrar istemeye gerek yok
        refetchOnWindowFocus: false,
        // 4xx tekrar denemekle düzelmez; ağ hatası ve 503 (Docker açılıyor olabilir) bir kez daha denenir
        retry: (sayac, hata) => sayac < 1 && (hata?.durum == null || hata.durum >= 500),
      },
    },
  })
}

// Bir kampüsün bütün anahtarları bu önekle başlar: tek seferde geçersiz kılmak için
export const kampusAnahtari = (kampus) => ['kampus', kampus]

export const useSaglik = () => useQuery({ queryKey: ['saglik'], queryFn: uclar.saglik })
export const useKampusler = () => useQuery({ queryKey: ['kampusler'], queryFn: uclar.kampusler })

const kampusSorgusu = (kampus, ad, fn) => ({ queryKey: [...kampusAnahtari(kampus), ad], queryFn: fn, enabled: !!kampus })

export const useBinalar = (kampus) => useQuery(kampusSorgusu(kampus, 'binalar', () => uclar.binalar(kampus)))
export const useCihazlar = (kampus) => useQuery(kampusSorgusu(kampus, 'cihazlar', () => uclar.cihazlar(kampus)))
export const useBaglantilar = (kampus) => useQuery(kampusSorgusu(kampus, 'baglantilar', () => uclar.baglantilar(kampus)))
// Mantıksal ekran: bina içi hatlar dahil bütün bağlantılar (ayrı anahtar; harita/3B'nin omurga listesi değişmez)
// yalnizOnbellek: Harita/3B bu listeyi kendisi indirmez; Mantıksal açıldıysa önbellekte olanı kullanır (seçili kablonun binası)
export const useTumBaglantilar = (kampus, { yalnizOnbellek = false } = {}) => useQuery({
  ...kampusSorgusu(kampus, 'baglantilar-hepsi', () => uclar.baglantilar(kampus, true)),
  ...(yalnizOnbellek ? { enabled: false } : {}),
})
// Seçili cihazın detayı (model, port doluluğu). kod bir cihaz değilse (bina ya da bağlantı) istek atılmaz.
export const useCihazDetay = (kampus, kod) => useQuery({
  ...kampusSorgusu(kampus, 'cihaz', () => uclar.cihazDetay(kampus, kod)),
  queryKey: [...kampusAnahtari(kampus), 'cihaz', kod], enabled: !!kampus && !!kod,
})
export const useKatalogCihazlar = (kampus) => useQuery(kampusSorgusu(kampus, 'katalog-cihazlar', () => uclar.katalogCihazlar(kampus)))
export const useKatalogKablolar = (kampus) => useQuery(kampusSorgusu(kampus, 'katalog-kablolar', () => uclar.katalogKablolar(kampus)))

/** Adresteki kampüsün listedeki kaydı (salt_okunur, deneme_kampusu dahil; ADR-031) ya da null. */
export function useKampusBilgisi(kampus) {
  const { data } = useKampusler()
  return data?.find((k) => k.kod === kampus) ?? null
}

/**
 * Yazılabilir mi? Veritabanı deposu erişilebilirken (CSV deposu salt okunur: 405; Docker kapalı: 503) ve kampüs
 * korunmuyorken (403, ADR-031). Arayüz yazma düğmelerini buna göre gösterir; yine de backend son sözü söyler.
 */
export function useYazilabilir(kampus) {
  const { data } = useSaglik()
  return yazilabilirMi(data, useKampusBilgisi(kampus))
}

// Bina türleri sabit listedir (backend alan/bina_turu.py), kampüse bağlı değildir: bir kez indirilir
export const useBinaTurleri = () => useQuery({ queryKey: ['bina-turleri'], queryFn: uclar.binaTurleri, staleTime: Infinity })

export const useUyarilar = (kampus) => useQuery(kampusSorgusu(kampus, 'uyarilar', () => uclar.uyarilar(kampus)))
// Analiz: kampüs anahtarı altında; her yazma kampüsün sorgularını geçersiz kıldığı için kendiliğinden yenilenir
export const useAnalizKapasite = (kampus) => useQuery(kampusSorgusu(kampus, 'analiz-kapasite', () => uclar.analizKapasite(kampus)))
export const useAnalizYedeklilik = (kampus) => useQuery(kampusSorgusu(kampus, 'analiz-yedeklilik', () => uclar.analizYedeklilik(kampus)))

// Bina şekli olmayan kampüste 404 normaldir (3B şekilsiz binaları ayrıca çizer, ADR-029): null döner
export const useBinaSekilleri = (kampus) => useQuery(kampusSorgusu(kampus, 'bina-sekilleri', () =>
  uclar.binaSekilleri(kampus).catch((h) => { if (h.durum === 404) return null; throw h })))

// Kampüs sınırı (ADR-034): sınırı bilinmeyen kampüste 404 normaldir (Fırat), null döner; Harita sınırı çizmez
export const useKampusSiniri = (kampus) => useQuery(kampusSorgusu(kampus, 'sinir', () =>
  uclar.sinir(kampus).catch((h) => { if (h.durum === 404) return null; throw h })))

// Bina eşleşmesi (ADR-038): yalnız Harita'da ve yazılabilir kampüste sorulur; uygun=false ise ekran görünmez
export const useEslesme = (kampus, acik = true) => useQuery({
  ...kampusSorgusu(kampus, 'eslesme', () => uclar.eslesme(kampus)), enabled: !!kampus && acik,
})

// 3B zemini (Seviye 2): zemini olmayan kampüste 404 normaldir, null döner. Yalnız 3B açıkken indirilir (~200 KB)
export const useKampusZemini = (kampus, acik = true) => useQuery({
  ...kampusSorgusu(kampus, 'zemin', () => uclar.zemin(kampus).catch((h) => { if (h.durum === 404) return null; throw h })),
  enabled: !!kampus && acik,
})

// Senaryo hiçbir şey yazmaz ama POST'tur; girdiye göre anahtarlanır (aynı senaryo tekrar hesaplanmaz)
export const useSenaryo = (kampus, arizali, kopan) => useQuery({
  ...kampusSorgusu(kampus, 'senaryo', () => uclar.senaryo(kampus, arizali, kopan)),
  queryKey: [...kampusAnahtari(kampus), 'senaryo', [...arizali].sort(), [...kopan].sort()],
  placeholderData: (onceki) => onceki,          // yeni sonuç gelene kadar eskisi ekranda kalsın (titreme yok)
})

// Bütün yazmaların tek yolu (arayüzdeki "servis" katmanı; backend'deki topoloji_servisi'nin karşılığı).
//
//   yaz({ baslik, istek, zincirIstek })
//     1. istek() çalışır (uclar.js'teki POST/PATCH/DELETE)
//     2. başarılıysa: o kampüsün bütün sorguları geçersiz kılınır (ekranlar ve sağlık sayaçları yeniden çeker;
//        backend'deki "yazınca önbelleği temizle" ilkesinin karşılığı) + bildirim (yeni uyarılar, SPOF 25 → 26)
//     3. 409 + silinecekler listesi: onay penceresi; "Hepsini sil" → zincirIstek()
//     4. diğer hatalar: bildirim (422'de alan hataları da döner, form işaretler); 503/405'te sağlık, 403'te kampüs
//        listesi (salt_okunur) yeniden sorulur
//   Dönüş: yanıt (başarı) ya da null (vazgeçildi / hata). Hata olsa da fırlatmaz: çağıran yalnız sonucu kontrol eder.
//
//   form: formun sabit adı (ör. 'katalog-model', 'cihaz-ekle'). Verilirse o formun hata bildirimleri hatırlanır:
//   aynı formun yeni hatası eskisinin yerine geçer, başarısı da eski hatayı kapatır (P7b, 8 Aralık: düzeltilip
//   kaydedilen formun "Geçersiz istek" bildirimi "Kaydedildi"nin yanında 8 sn kalıyordu). Neden başlık değil de
//   ayrı ad? Başlık girdiye göre değişir ("MUH-AS09 eklendi"); form aynı kalır. Başka formun hatası kapanmaz.
//
//   sessiz: başarı bildirimi çıkmaz (yeni uyarı varsa yine çıkar). Eşleşme onayında art arda 20 kayıt yapılır; sonucu kart
//   gösterir, bildirimler haritanın ortasını kapatırdı (ADR-038). Hatalar her zaman bildirilir.
import { useCallback, useRef } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { kampusAnahtari } from '../api/sorgular.js'
import { hataGosterimi } from '../alan/hata_esleme.js'
import { yazmaBildirimi } from '../alan/yazma.js'
import { useBildirim } from './Bildirimler.jsx'
import { useKampus } from './kampus.js'
import { useOnay } from './Onay.jsx'

export function useYazma() {
  const kampus = useKampus()
  const qc = useQueryClient()
  const { bildir, kapat } = useBildirim()
  const { onayIste } = useOnay()
  const formHatalari = useRef(new Map())          // form adı → o formun ekrandaki hata bildiriminin kimliği

  const eskiHatayiKapat = useCallback((form) => {
    if (!form || !formHatalari.current.has(form)) return
    kapat(formHatalari.current.get(form))
    formHatalari.current.delete(form)
  }, [kapat])

  const yaz = useCallback(async function calistir({ baslik, istek, zincirIstek, alanHatasi, form, sessiz }) {
    try {
      const yanit = await istek()
      await qc.invalidateQueries({ queryKey: kampusAnahtari(kampus) })
      eskiHatayiKapat(form)
      if (!sessiz || yanit?.uyarilar?.length) bildir(yazmaBildirimi(baslik, yanit))
      return yanit
    } catch (hata) {
      const g = hataGosterimi(hata)
      if (g.tur === 'onay' && zincirIstek) {
        if (await onayIste(g)) return calistir({ baslik, istek: zincirIstek, form, sessiz })
        return null
      }
      if (g.tur === 'serit') qc.invalidateQueries({ queryKey: ['saglik'] })
      if (g.kimlik === 'korunan') qc.invalidateQueries({ queryKey: ['kampusler'] })   // 403: salt_okunur'u tazele
      if (g.alanlar && alanHatasi) alanHatasi(g.alanlar, g.alanIpuclari ?? {})   // ipuçları: katalog formu (P7b)
      eskiHatayiKapat(form)
      const id = bildir({ seviye: g.seviye, baslik: g.baslik, mesaj: ` ${g.mesaj}`, ayrintilar: g.ayrintilar })
      if (form) formHatalari.current.set(form, id)
      return null
    }
  }, [kampus, qc, bildir, onayIste, eskiHatayiKapat])
  return yaz
}

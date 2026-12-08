// Simülasyon şeridi (P4): simülasyon açıkken her sekmede üstte durur. "Gerçek veri değişmedi" der, etkinin özetini
// (backend /senaryo yanıtından, alan/simulasyon.js: simulasyonOzeti) ve arızalı öğeleri gösterir; tek tıkla çıkılır.
// Neden iskelette (sekmede değil)? Simülasyon sekme değişince sürer (durum/Simulasyon.jsx); kullanıcı hangi ekranda
// olursa olsun gördüğü renklerin bir senaryo olduğunu bilmeli. Senaryo hesabı hata verirse bildirim de buradan.
import { useEffect, useRef } from 'react'
import { senaryoHataBildirimi, senaryoHataKarari, simulasyonAktif, simulasyonOzeti } from '../alan/simulasyon.js'
import { useBildirim } from '../durum/Bildirimler.jsx'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import s from './SimulasyonSeridi.module.css'

export default function SimulasyonSeridi() {
  const sim = useSimulasyon()
  const { bildir } = useBildirim()
  const aktif = simulasyonAktif(sim)
  // Senaryo hatası (8 Aralık): simülasyon kapalıyken de boş bir /senaryo isteği gider; Harita ve 3B binaların temel
  // durumunu (arıza olmadan çevrimdışı/yedekte) bu yanıttan boyar, bu yüzden istek kapatılamaz. Önceden o isteğin hatası
  // da "simülasyon hatası" diye bildiriliyor, simülasyon başlayınca ikinci bildirim geliyordu (çift bildirim).
  // Şimdi: kapalıyken kendi mesajıyla ("Bina durumları hesaplanamadı"), açıkken simülasyon hatası olarak.
  // Kaç kez bildirileceği alan/simulasyon.js: senaryoHataKarari'nda (temel hata düzelene kadar bir kez; simülasyon
  // hatası her denemede bir kez; aynı hata hiç tekrar edilmez).
  const onceki = useRef({ hata: null, temel: false })
  useEffect(() => {
    const k = senaryoHataKarari(onceki.current, { hata: sim.hata, aktif, gercekSonuc: !!sim.sonuc && !sim.yerTutucu })
    onceki.current = k.durum
    if (k.bildir) bildir(senaryoHataBildirimi(sim.hata, aktif))
  }, [sim.hata, sim.sonuc, sim.yerTutucu, aktif, bildir])
  if (!aktif) return null
  return (
    <div className={s.serit} role="status" data-testid="simulasyon-seridi">
      <b className={s.etiket}>SİMÜLASYON</b>
      <span className={s.not}>gerçek veri değişmedi · düzenleme kapalı</span>
      <span className={s.ozet} data-testid="simulasyon-ozeti">{simulasyonOzeti(sim.sonuc)}</span>
      <span className={s.ogeler}>
        {sim.arizali.map((k) => (
          <button key={k} className={s.cip} onClick={() => sim.cihazDegistir(k)} title="Bu arızayı kaldır">⚠ <code>{k}</code> ✕</button>
        ))}
        {sim.kopan.map((k) => (
          <button key={k} className={s.cip} onClick={() => sim.hatDegistir(k)} title="Bu kabloyu onar">✂ <code>{k}</code> ✕</button>
        ))}
      </span>
      <button className={s.cik} onClick={sim.sifirla}>Simülasyondan çık</button>
    </div>
  )
}

// Simülasyon şeridi (P4): simülasyon açıkken her sekmede üstte durur. "Gerçek veri değişmedi" der, etkinin özetini
// (backend /senaryo yanıtından, alan/simulasyon.js: simulasyonOzeti) ve arızalı öğeleri gösterir; tek tıkla çıkılır.
// Neden iskelette (sekmede değil)? Simülasyon sekme değişince sürer (durum/Simulasyon.jsx); kullanıcı hangi ekranda
// olursa olsun gördüğü renklerin bir senaryo olduğunu bilmeli. Senaryo hesabı hata verirse bildirim de buradan.
import { useEffect } from 'react'
import { hataGosterimi } from '../alan/hata_esleme.js'
import { simulasyonAktif, simulasyonOzeti } from '../alan/simulasyon.js'
import { useBildirim } from '../durum/Bildirimler.jsx'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import s from './SimulasyonSeridi.module.css'

export default function SimulasyonSeridi() {
  const sim = useSimulasyon()
  const { bildir } = useBildirim()
  useEffect(() => { if (sim.hata) bildir(hataGosterimi(sim.hata)) }, [sim.hata, bildir])
  if (!simulasyonAktif(sim)) return null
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

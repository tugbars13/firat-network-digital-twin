// Silme onayı: "MUH-AS01 ile birlikte 13 bağlantı silinecek" + kodların listesi. Esc ve "Vazgeç" iptal eder.
// role="alertdialog": ekran okuyucu açılır açılmaz okur; odak "Vazgeç"te başlar (yanlışlıkla Enter silmesin).
import { useEffect, useRef } from 'react'
import s from './OnayPenceresi.module.css'

const GOSTERILEN = 24

// evetMetni: onay düğmesi (varsayılan zincirli silme için "Hepsini sil"; boş bina silmede "Sil", P5)
export default function OnayPenceresi({ baslik, mesaj, ozet, gruplar = [], evetMetni = 'Hepsini sil', onEvet, onHayir }) {
  const vazgec = useRef(null)
  useEffect(() => {
    vazgec.current?.focus()
    const tus = (e) => { if (e.key === 'Escape') onHayir() }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  }, [onHayir])
  return (
    <div className={s.perde} onClick={onHayir}>
      <div className={s.pencere} role="alertdialog" aria-modal="true" aria-labelledby="onay-baslik"
        onClick={(e) => e.stopPropagation()}>
        <h2 id="onay-baslik">{baslik}</h2>
        <p className={s.mesaj}>{mesaj}</p>
        {ozet && <p className={s.ozet}>Birlikte silinecek: <b>{ozet}</b></p>}
        {gruplar.map((g) => (
          <section key={g.alan}>
            <h3>{g.ad} ({g.kodlar.length})</h3>
            <div className={s.kodlar}>
              {g.kodlar.slice(0, GOSTERILEN).map((k) => <code key={k}>{k}</code>)}
              {g.kodlar.length > GOSTERILEN && <span>ve {g.kodlar.length - GOSTERILEN} tane daha</span>}
            </div>
          </section>
        ))}
        <div className={s.dugmeler}>
          <button ref={vazgec} className={s.ikincil} onClick={onHayir}>Vazgeç</button>
          <button className={s.tehlike} onClick={onEvet}>{evetMetni}</button>
        </div>
      </div>
    </div>
  )
}

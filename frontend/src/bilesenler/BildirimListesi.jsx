import { useBildirim } from '../durum/Bildirimler.jsx'
import s from './BildirimListesi.module.css'

export default function BildirimListesi() {
  const { liste, kapat } = useBildirim()
  return (
    <div className={s.liste} role="status" aria-live="polite">
      {liste.map((b) => (
        <div key={b.id} className={`${s.bildirim} ${s[b.seviye] ?? ''}`} data-testid="bildirim">
          <div className={s.govde}>
            <b>{b.baslik}</b>{b.mesaj}
            {b.ayrintilar?.length > 0 && <ul>{b.ayrintilar.map((m) => <li key={m}>{m}</li>)}</ul>}
          </div>
          <button type="button" className={s.kapat} aria-label={`Bildirimi kapat: ${b.baslik}`} title="Kapat"
            onClick={() => kapat(b.id)}>✕</button>
        </div>
      ))}
    </div>
  )
}

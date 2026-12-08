// Cihaz kataloğu paleti (Packet Tracer'daki cihaz çubuğunun karşılığı). Katalog backend'den (GET katalog/cihazlar);
// yeni model koda dokunmadan katalogda eklenince burada da görünür (P7).
// İki kullanım: (1) bir modeli bir binanın üzerine sürükle-bırak; (2) klavye/tek tık: seçili binaya ekle.
import { paletGruplari } from '../../alan/yazma.js'
import { TUR_AD } from '../../alan/etiketler.js'
import s from './Mantiksal.module.css'

export const SURUKLEME_TURU = 'application/x-kampus-cihaz'

export default function Palet({ katalog, yazilabilir, seciliBina, onSec }) {
  const genis = typeof window === 'undefined' || window.innerWidth >= 1366
  return (
    <details className={s.palet} open={genis} aria-label="Cihaz kataloğu">
      <summary>Cihaz kataloğu</summary>
      {!yazilabilir ? (
        <p className={s.paletNot} data-testid="palet-kapali">Salt okunur: bu kampüste ya da bu depoda düzenleme kapalı (nedeni üstteki şeritte).</p>
      ) : (
        <>
          <p className={s.paletNot}>
            Bir modeli bir binanın üzerine sürükleyin
            {seciliBina ? <> ya da tıklayıp seçili binaya (<code>{seciliBina}</code>) ekleyin.</> : <> ya da önce bir bina seçip tıklayın.</>}
          </p>
          {paletGruplari(katalog).map((g) => (
            <section key={g.tur}>
              <h3>{TUR_AD[g.tur] ?? g.tur}</h3>
              {g.modeller.map((m) => (
                <button key={m.model} type="button" className={s.paletOge} draggable title={`${m.model} · ${m.port_sayisi} port`}
                  onDragStart={(e) => {
                    e.dataTransfer.setData(SURUKLEME_TURU, JSON.stringify({ tur: m.tur, model: m.model }))
                    e.dataTransfer.effectAllowed = 'copy'
                  }}
                  onClick={() => onSec({ tur: m.tur, model: m.model })}>
                  {m.model}
                </button>
              ))}
            </section>
          ))}
        </>
      )}
    </details>
  )
}

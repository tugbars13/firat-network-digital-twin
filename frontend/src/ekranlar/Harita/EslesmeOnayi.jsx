// Bina adı onay kartı (ADR-038): "VET – Veteriner Fakültesi = bu bina mı?" Harita'nın altında durur; aday bina haritada
// vurgulu ve ortadadır (Harita2B). Elle ad yazılmaz: ad örnek kampüsten gelir, kullanıcı yalnız binayı gösterir.
import { useEffect, useRef } from 'react'
import { adayGerekcesi, ilerlemeMetni, tusKarari } from '../../alan/bina_eslesme.js'
import s from './EslesmeOnayi.module.css'

const DURUM_AD = { eslesti: 'eşleşti', haritada_yok: 'haritada yok', emin_degil: 'emin değilim' }

export default function EslesmeOnayi({ durum, soru, aday, sonKarar, onKarar, onHayir, onKapat }) {
  const kart = useRef(null)
  // Her soruda odak karta döner: son tıklanan düğmede ("Haritada yok") kalsaydı sonraki Enter ona basardı
  useEffect(() => { kart.current?.focus() }, [soru?.kod, aday?.kod])
  useEffect(() => {
    const tus = (e) => {
      if (e.key === 'Escape') { onKapat(); return }
      const k = tusKarari(e, !!aday)
      if (!k) return
      e.preventDefault()
      if (k === 'evet') onKarar(soru.kod, 'evet', aday.kod)
      else onHayir()
    }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  })

  return (
    <section className={s.kart} ref={kart} tabIndex={-1} aria-label="Bina adı onayı">
      <header className={s.ust}>
        <b data-testid="eslesme-ilerleme">{ilerlemeMetni(durum)}</b>
        <progress value={durum.karar_verilen} max={durum.toplam} aria-label="İlerleme" />
        {sonKarar && <button onClick={() => onKarar(sonKarar, 'geri_al')}>↶ {sonKarar} kararını geri al</button>}
        <button onClick={onKapat} aria-label="Onay ekranını kapat">✕</button>
      </header>
      {soru ? (
        <>
          <h2>{soru.kod} – {soru.ad} {aday ? '= bu bina mı?' : ''}</h2>
          <p>{aday ? `${adayGerekcesi(aday)} · ${aday.alan_m2} m²` : 'Haritada doğru binaya tıkla.'}</p>
          <div className={s.dugmeler}>
            {aday && <button className={s.evet} onClick={() => onKarar(soru.kod, 'evet', aday.kod)}>✅ Evet <kbd>Enter</kbd></button>}
            {aday && <button onClick={onHayir}>❌ Hayır <kbd>Backspace</kbd></button>}
            <button onClick={() => onKarar(soru.kod, 'haritada_yok')}>Haritada yok</button>
            <button onClick={() => onKarar(soru.kod, 'emin_degil')}>Emin değilim</button>
          </div>
        </>
      ) : (
        <>
          <h2>Bütün binalara karar verildi</h2>
          <ul className={s.sonuc}>
            {durum.binalar.map((b) => (
              <li key={b.kod}>
                <span><code>{b.kod}</code> {b.ad}: <b>{DURUM_AD[b.durum] ?? b.durum}</b></span>
                {b.geri_alinabilir && <button onClick={() => onKarar(b.kod, 'geri_al')} aria-label={`${b.kod} yeniden sor`}>Yeniden sor</button>}
              </li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

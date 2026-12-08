// Cihaz ekleme ve düzenleme formu (P3; P10'da 3B yan panelinden de kullanılacak).
// Ekleme: alanlar backend'in önerisiyle dolu gelir (GET cihazlar/oneri: kod, ad, IP, model); kullanıcı değiştirmezse
// POST aynı değerleri üretir. Düzenleme: yalnız değişen alanlar gönderilir (alan/yazma.js: degisenAlanlar).
// Doğrulama formda YAPILMAZ (kural backend'de): 422'deki alan hataları ilgili alanın altına yazılır.
import { useEffect, useRef, useState } from 'react'
import { TUR_AD } from '../alan/etiketler.js'
import s from './CihazFormu.module.css'
import o from './OnayPenceresi.module.css'

export default function CihazFormu({ baslik, tur, bina, baslangic, modeller = [], kodVar = false, alanHatalari = {},
  onKaydet, onVazgec }) {
  const [f, setF] = useState(() => ({ kod: '', ad: '', kat: '', yonetim_ip: '', model: '', ...baslangic }))
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const ilk = useRef(null)
  useEffect(() => {
    ilk.current?.focus()
    const tus = (e) => { if (e.key === 'Escape') onVazgec() }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  }, [onVazgec])
  // Etiket alana htmlFor ile bağlı; hata mesajı etiketin DIŞINDA ve aria-describedby ile (ekran okuyucu alanın adını
  // "Kat" olarak, hatayı ayrıca okur)
  // Düz fonksiyon (bileşen DEĞİL): içeride tanımlı bir bileşen her tuşta yeniden kurulur ve imleç alandan düşerdi
  const alan = ({ ad, etiket, kod = false, genis = false }, children) => {
    const props = {
      id: `cihaz-${ad}`, value: f[ad] ?? '', className: kod ? s.kod : undefined,
      onChange: (e) => setF((x) => ({ ...x, [ad]: e.target.value })),
      'aria-invalid': !!alanHatalari[ad], 'aria-describedby': alanHatalari[ad] ? `hata-${ad}` : undefined,
    }
    return (
      <div key={ad} className={`${s.alan} ${genis ? s.genis : ''}`}>
        <label htmlFor={props.id}>{etiket}</label>
        {children(props)}
        {alanHatalari[ad] && <span id={`hata-${ad}`} className={s.hata}>{alanHatalari[ad]}</span>}
      </div>
    )
  }
  const gonder = async (e) => {
    e.preventDefault()
    setGonderiliyor(true)
    try { await onKaydet(f) } finally { setGonderiliyor(false) }
  }
  return (
    <div className={o.perde} onClick={onVazgec}>
      <form className={o.pencere} role="dialog" aria-modal="true" aria-labelledby="form-baslik" onClick={(e) => e.stopPropagation()}
        onSubmit={gonder}>
        <h2 id="form-baslik">{baslik}</h2>
        <p className={s.alt}>{TUR_AD[tur] ?? tur} · bina <code>{bina}</code> · sentetik kayıt</p>
        <div className={s.izgara}>
          {kodVar && alan({ ad: 'kod', etiket: 'Kod', kod: true }, (p) => <input ref={ilk} {...p} />)}
          {alan({ ad: 'ad', etiket: 'Ad' }, (p) => <input ref={kodVar ? undefined : ilk} {...p} />)}
          {alan({ ad: 'kat', etiket: 'Kat' }, (p) => <input type="number" {...p} placeholder="boş bırakılabilir" />)}
          {alan({ ad: 'yonetim_ip', etiket: 'Yönetim IP', kod: true }, (p) => <input {...p} placeholder="boş = IP'siz" />)}
          {alan({ ad: 'model', etiket: 'Model', genis: true },
            (p) => <select {...p}>{modeller.map((m) => <option key={m.model} value={m.model}>{m.model}</option>)}</select>)}
        </div>
        <div className={o.dugmeler}>
          <button type="button" className={o.ikincil} onClick={onVazgec}>Vazgeç</button>
          <button type="submit" className={o.birincil} disabled={gonderiliyor}>{gonderiliyor ? 'Kaydediliyor…' : 'Kaydet'}</button>
        </div>
      </form>
    </div>
  )
}

// Bina ekleme ve düzenleme formu (P5; ekleme: Harita'da "Bina ekle" → haritaya tıkla; düzenleme: panelde "Düzenle").
// CihazFormu ile aynı yaklaşım:
// - Doğrulama formda YAPILMAZ: kural backend'de (kod biçimi, kat sınırı, tür listesi, ikinci veri merkezi).
//   422'deki alan hataları ilgili alanın altına yazılır (alan/hata_esleme.js: alanMesaji, Türkçe).
// - Konum tıklanan noktadan gelir ve formda yalnız gösterilir (değiştirmek için Vazgeç → başka noktaya tıkla).
// - Kullanıcı sayısı varsayılanı boştur (Tuğba, 8 Aralık): AP/switch önerisi (K1/K2/K5) buna dayanır, tahmin yazılmasın.
// Düzenleme modu (bina verilirse): alanlar binanın değerleriyle dolu, kod salt okunur (kod değiştirilemez: cihaz kodları
// binanın koduyla başlar). Kaydet formun değerlerini verir; yalnız değişenleri ayıklamak çağıranın işidir
// (alan/harita_duzenleme.js: binaDegisenAlanlar).
import { useEffect, useRef, useState } from 'react'
import s from './CihazFormu.module.css'
import o from './OnayPenceresi.module.css'

export default function BinaFormu({ yer = null, bina = null, turler = [], alanHatalari = {}, onKaydet, onVazgec }) {
  const duzenleme = !!bina
  const [f, setF] = useState(() => (bina
    ? { kod: bina.kod, ad: bina.ad ?? '', tur: bina.tur ?? '', kat: String(bina.kat ?? ''), kullanici: String(bina.kullanici ?? ''),
        ag_kapsaminda: bina.ag_kapsaminda !== false }
    : { kod: '', ad: '', tur: '', kat: '', kullanici: '', ag_kapsaminda: true }))
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const ilk = useRef(null)
  useEffect(() => {
    ilk.current?.focus()
    const tus = (e) => { if (e.key === 'Escape') onVazgec() }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  }, [onVazgec])
  // Düz fonksiyon (bileşen DEĞİL): içeride tanımlı bir bileşen her tuşta yeniden kurulur ve imleç alandan düşerdi
  const alan = ({ ad, etiket, kod = false, genis = false }, children) => {
    const props = {
      id: `bina-${ad}`, value: f[ad], className: kod ? s.kod : undefined,
      onChange: (e) => setF((x) => ({ ...x, [ad]: e.target.value })),
      'aria-invalid': !!alanHatalari[ad], 'aria-describedby': alanHatalari[ad] ? `bina-hata-${ad}` : undefined,
    }
    return (
      <div key={ad} className={`${s.alan} ${genis ? s.genis : ''}`}>
        <label htmlFor={props.id}>{etiket}</label>
        {children(props)}
        {alanHatalari[ad] && <span id={`bina-hata-${ad}`} className={s.hata}>{alanHatalari[ad]}</span>}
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
      <form className={o.pencere} role="dialog" aria-modal="true" aria-labelledby="bina-form-baslik"
        onClick={(e) => e.stopPropagation()} onSubmit={gonder}>
        <h2 id="bina-form-baslik">{duzenleme ? 'Binayı düzenle' : 'Bina ekle'}</h2>
        <p className={s.alt}>
          {duzenleme
            ? <>Kod değiştirilemez · konum için Harita'da &quot;Taşı&quot; · sentetik kayıt</>
            : <>Konum <code>{yer.enlem.toFixed(5)}, {yer.boylam.toFixed(5)}</code> · haritadan · sentetik kayıt</>}
        </p>
        <div className={s.izgara}>
          {alan({ ad: 'kod', etiket: 'Kod', kod: true }, (p) => (duzenleme
            ? <input {...p} readOnly aria-readonly="true" title="Kod değiştirilemez" />
            : <input ref={ilk} {...p} placeholder="ör. SPR" />))}
          {alan({ ad: 'ad', etiket: 'Ad' }, (p) => <input ref={duzenleme ? ilk : undefined} {...p} />)}
          {alan({ ad: 'tur', etiket: 'Tür', genis: true }, (p) => (
            <select {...p}>
              <option value="">Seçin…</option>
              {turler.map((t) => <option key={t.ad} value={t.ad} title={t.aciklama}>{t.ad}</option>)}
            </select>
          ))}
          {alan({ ad: 'kat', etiket: 'Kat' }, (p) => <input type="number" {...p} />)}
          {alan({ ad: 'kullanici', etiket: 'Kullanıcı sayısı' }, (p) => <input type="number" {...p} placeholder="tepe kullanıcı" />)}
          {/* ADR-035: ağ yalnız kapsamdaki binalarda kurulur; kapsam dışı bina analiz uyarılarına girmez */}
          <div className={`${s.alan} ${s.genis}`}>
            <label className={s.onay}>
              <input type="checkbox" id="bina-ag_kapsaminda" checked={f.ag_kapsaminda}
                onChange={(e) => setF((x) => ({ ...x, ag_kapsaminda: e.target.checked }))} />
              {' '}Ağ kapsamında
            </label>
            <small className={s.alt}>Kapsam dışı binaya cihaz eklenemez; SPOF, 20:1 ve K2/K5/K7 uyarılarına girmez.</small>
            {alanHatalari.ag_kapsaminda && <span className={s.hata}>{alanHatalari.ag_kapsaminda}</span>}
          </div>
        </div>
        <div className={o.dugmeler}>
          <button type="button" className={o.ikincil} onClick={onVazgec}>Vazgeç</button>
          <button type="submit" className={o.birincil} disabled={gonderiliyor}>{gonderiliyor ? 'Kaydediliyor…' : 'Kaydet'}</button>
        </div>
      </form>
    </div>
  )
}

// "Yeni model" formu (H3 P7b; CihazFormu ile aynı kalıp). Kataloğa bu kampüse ÖZEL cihaz modeli ekler (ADR-033).
//
// Doğrulama formda YAPILMAZ: kurallar backend'de (alan/katalog.py). 422/409'daki bulgular alanın altına yazılır,
// "Nasıl düzeltirim?" ipucu da hemen altına (alanHatalari, alanIpuclari; alan/hata_esleme.js: kuralAlanlari).
// Fiyat kaynağı gönderilmez: backend her zaman "Kasım 2026 tasarım varsayımı" yazar; form bunu açıkça söyler.
import { useEffect, useRef, useState } from 'react'
import { BOS_MODEL_FORMU, FIYAT_NOTU, TUR_SIRASI } from '../alan/katalog.js'
import { TUR_AD } from '../alan/etiketler.js'
import s from './CihazFormu.module.css'
import o from './OnayPenceresi.module.css'

export default function KatalogFormu({ baslangic, alanHatalari = {}, alanIpuclari = {}, onKaydet, onVazgec }) {
  const [f, setF] = useState(() => ({ ...BOS_MODEL_FORMU, ...baslangic }))
  const [gonderiliyor, setGonderiliyor] = useState(false)
  const ilk = useRef(null)
  useEffect(() => {
    ilk.current?.focus()
    const tus = (e) => { if (e.key === 'Escape') onVazgec() }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  }, [onVazgec])

  // Düz fonksiyon (bileşen değil): içeride tanımlı bileşen her tuşta yeniden kurulur, imleç alandan düşerdi
  const alan = ({ ad, etiket, genis = false, not }, children) => {
    const hata = alanHatalari[ad]
    const ipucu = hata ? alanIpuclari[ad] : null
    const aciklama = [hata && `hata-${ad}`, ipucu && `ipucu-${ad}`, not && `not-${ad}`].filter(Boolean).join(' ') || undefined
    const props = {
      id: `model-${ad}`, value: f[ad] ?? '', onChange: (e) => setF((x) => ({ ...x, [ad]: e.target.value })),
      'aria-invalid': !!hata, 'aria-describedby': aciklama,
    }
    return (
      <div key={ad} className={`${s.alan} ${genis ? s.genis : ''}`}>
        <label htmlFor={props.id}>{etiket}</label>
        {children(props)}
        {not && <span id={`not-${ad}`} className={s.not}>{not}</span>}
        {hata && <span id={`hata-${ad}`} className={s.hata} data-testid={`hata-${ad}`}>{hata}</span>}
        {ipucu && <span id={`ipucu-${ad}`} className={s.ipucu}>Nasıl düzeltirim? {ipucu}</span>}
      </div>
    )
  }
  const gonder = async (e) => {
    e.preventDefault()
    setGonderiliyor(true)
    try { await onKaydet(f) } finally { setGonderiliyor(false) }
  }
  // type="text" + inputMode: tarayıcı geçersiz sayıyı sessizce "" yapmasın; değer olduğu gibi backend'e gider
  const sayi = (p, ondalik = false) => <input {...p} inputMode={ondalik ? 'decimal' : 'numeric'} autoComplete="off" />

  return (
    <div className={o.perde} onClick={onVazgec}>
      <form className={o.pencere} role="dialog" aria-modal="true" aria-labelledby="model-form-baslik"
        onClick={(e) => e.stopPropagation()} onSubmit={gonder}>
        <h2 id="model-form-baslik">Yeni model</h2>
        <p className={s.alt}>Bu kampüse özel · yalnız ekleme (düzenleme ve silme yok) · sentetik kayıt.
          Marka ve gerçek ürün adı kullanmayın.</p>
        <div className={s.izgara}>
          {alan({ ad: 'model', etiket: 'Model adı', genis: true },
            (p) => <input ref={ilk} {...p} placeholder="ör. 48 port erişim switch'i, 10G uplink" />)}
          {alan({ ad: 'tur', etiket: 'Tür', genis: true },
            (p) => <select {...p}>{TUR_SIRASI.map((t) => <option key={t} value={t}>{TUR_AD[t] ?? t}</option>)}</select>)}
          {alan({ ad: 'port_sayisi', etiket: 'Erişim portu sayısı' }, (p) => sayi({ ...p, placeholder: 'ör. 48 (AP: 0)' }))}
          {alan({ ad: 'port_hizi_gbps', etiket: 'Port hızı (Gbps)' }, (p) => sayi({ ...p, placeholder: 'ör. 1' }, true))}
          {alan({ ad: 'uplink_sayisi', etiket: 'Uplink sayısı' }, (p) => sayi({ ...p, placeholder: 'boş = 0' }))}
          {alan({ ad: 'uplink_hizi_gbps', etiket: 'Uplink hızı (Gbps)' }, (p) => sayi({ ...p, placeholder: 'ör. 10' }, true))}
          {alan({ ad: 'birim_fiyat', etiket: 'Birim fiyat (TL)', genis: true, not: `Fiyat ${FIYAT_NOTU}; ölçüm ya da üretici fiyatı değil.` },
            (p) => sayi({ ...p, placeholder: 'ör. 60000' }, true))}
        </div>
        <div className={o.dugmeler}>
          <button type="button" className={o.ikincil} onClick={onVazgec}>Vazgeç</button>
          <button type="submit" className={o.birincil} disabled={gonderiliyor}>{gonderiliyor ? 'Kaydediliyor…' : 'Ekle'}</button>
        </div>
      </form>
    </div>
  )
}

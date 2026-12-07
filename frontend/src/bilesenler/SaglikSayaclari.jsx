// Sağlık sayaçları: GET /uyarilar → ozet (alan/sayaclar.js). Yazmadan sonra Query bu sorguyu geçersiz kılar
// (P3'ten itibaren), sayaçlar kendiliğinden güncellenir.
import { useUyarilar } from '../api/sorgular.js'
import { sayaclariHazirla } from '../alan/sayaclar.js'
import { useKampus } from '../durum/kampus.js'
import s from './SaglikSayaclari.module.css'

export default function SaglikSayaclari() {
  const kampus = useKampus()
  const { data } = useUyarilar(kampus)
  return (
    <ul className={s.sayaclar} aria-label="Ağ sağlığı">
      {sayaclariHazirla(data?.ozet).map((x) => (
        <li key={x.anahtar} className={`${s.sayac} ${s[x.durum] ?? ''}`} title={`${x.etiket}: ${x.aciklama}`}
          aria-label={`${x.etiket}: ${x.deger ?? 'bilinmiyor'}`}>
          <b>{x.deger ?? '–'}</b>
          <span className={s.uzun}>{x.etiket}</span><span className={s.kisa}>{x.kisa}</span>
        </li>
      ))}
    </ul>
  )
}

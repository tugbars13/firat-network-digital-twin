// Kampüs seçici: GET /api/kampusler. Seçim adresi değiştirir (/:kampus/:sekme); veri kampüse göre yeniden gelir.
// Üst çubukta KISA ad görünür ("Fırat Üniversitesi"); uzun ad ve "sentetik" ibaresi açılır listede ve ipucunda
// (CLAUDE.md değişmez kural 1). Nasıl? Görünen kutu bir <span>; üstüne saydam, gerçek bir <select> serilir:
// tıklayınca tarayıcının kendi listesi açılır (klavye ve ekran okuyucu desteği hazır), ama kapalıyken kısa ad görünür.
import { useNavigate, useParams } from 'react-router'
import { useKampusler } from '../api/sorgular.js'
import { kampusKisaAd } from '../alan/etiketler.js'
import s from './KampusSecici.module.css'

export default function KampusSecici() {
  const { kampus, sekme } = useParams()
  const navigate = useNavigate()
  const { data: kampusler = [] } = useKampusler()
  const secilen = kampusler.find((k) => k.kod === kampus)
  const uzunAd = secilen ? `${secilen.ad}${secilen.sentetik ? ' · sentetik veri' : ''}` : kampus
  return (
    <label className={s.secici} title={uzunAd}>
      <span className={s.gorunen} aria-hidden="true">
        <span className={s.ad}>{secilen ? kampusKisaAd(secilen.ad) : kampus}</span>
        {secilen?.sentetik && <span className={s.rozet}>sentetik</span>}
        <span className={s.ok}>▾</span>
      </span>
      <select className={s.liste} value={kampus} aria-label={`Kampüs: ${uzunAd}`}
        onChange={(e) => navigate(`/${e.target.value}/${sekme}`)}>
        {!secilen && <option value={kampus}>{kampus}</option>}
        {kampusler.map((k) => (
          <option key={k.kod} value={k.kod}>{k.ad}{k.sentetik ? ' · sentetik' : ''}</option>
        ))}
      </select>
    </label>
  )
}

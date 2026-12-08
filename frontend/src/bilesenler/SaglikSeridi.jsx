// Kalıcı şerit: backend kapalı, veritabanı yok (503), CSV deposu (salt okunur) ya da korunan örnek kampüs
// (ADR-031; kampüs yanıtındaki salt_okunur). Karar alan/hata_esleme.js: saglikSeridi; burada yalnız çizim.
// Korunan kampüste deneme kampüsüne geçiş bağlantısı aynı sekmeyi açar (Mantıksal'dan Mantıksal'a).
import { Link, useParams } from 'react-router'
import { useKampusBilgisi, useSaglik } from '../api/sorgular.js'
import { saglikSeridi } from '../alan/hata_esleme.js'
import { useKampus } from '../durum/kampus.js'
import s from './SaglikSeridi.module.css'

export default function SaglikSeridi() {
  const { data, error, refetch } = useSaglik()
  const kampus = useKampus()
  const { sekme } = useParams()
  const serit = saglikSeridi(data, error, useKampusBilgisi(kampus))
  if (!serit) return null
  return (
    <div className={`${s.serit} ${s[serit.seviye]}`} role={serit.seviye === 'bilgi' ? 'status' : 'alert'}
      data-testid={`serit-${serit.kimlik}`}>
      <b>{serit.baslik}</b>{' '}
      <span>
        {serit.seviye === 'bilgi' ? '· ' : ''}{serit.mesaj}
        {serit.gecis && <> <Link to={`/${serit.gecis}/${sekme ?? ''}`}>{serit.gecis}</Link></>}
      </span>
      {serit.seviye === 'hata' && <button onClick={() => refetch()}>Tekrar dene</button>}
    </div>
  )
}

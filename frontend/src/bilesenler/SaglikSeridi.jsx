// Kalıcı şerit: backend kapalı, veritabanı yok (503) ya da CSV deposu (salt okunur). alan/hata_esleme.js: saglikSeridi
import { useSaglik } from '../api/sorgular.js'
import { saglikSeridi } from '../alan/hata_esleme.js'
import s from './SaglikSeridi.module.css'

export default function SaglikSeridi() {
  const { data, error, refetch } = useSaglik()
  const serit = saglikSeridi(data, error)
  if (!serit) return null
  return (
    <div className={`${s.serit} ${s[serit.seviye]}`} role="alert">
      <b>{serit.baslik}</b><span>{serit.mesaj}</span>
      {serit.seviye === 'hata' && <button onClick={() => refetch()}>Tekrar dene</button>}
    </div>
  )
}

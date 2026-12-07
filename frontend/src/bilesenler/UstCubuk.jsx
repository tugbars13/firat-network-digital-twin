// Ortak iskeletin üst çubuğu (docs/arayuz_tasarimi.md bölüm 2):
// kampüs seçici · sekmeler · sağlık sayaçları · "Taslak modu" · ayarlar.
// Genişliğe göre bir, iki ya da üç satır (UstCubuk.module.css). Taslak modu ve Ayarlar H4'tedir; düğmeler yerini gösterir ama kapalıdır (title'da ne zaman geleceği).
import { NavLink, useLocation } from 'react-router'
import { SEKMELER } from '../alan/sekmeler.js'
import { useKampus } from '../durum/kampus.js'
import KampusSecici from './KampusSecici.jsx'
import SaglikSayaclari from './SaglikSayaclari.jsx'
import s from './UstCubuk.module.css'

export default function UstCubuk() {
  const kampus = useKampus()
  const { search } = useLocation()      // sekme değişince seçili öğe (?secili=) korunur
  return (
    <header className={s.cubuk}>
      <div className={s.marka}><span className={s.logo} aria-hidden="true" /><span className={s.markaAd}>Kampüs Ağı Dijital İkizi</span></div>
      <div className={s.secici}><KampusSecici /></div>
      <nav className={s.sekmeler} aria-label="Ekranlar">
        {SEKMELER.map((t) => (
          <NavLink key={t.yol} to={{ pathname: `/${kampus}/${t.yol}`, search }}
            className={({ isActive }) => `${s.sekme} ${isActive ? s.aktif : ''}`}>
            {t.ad}
          </NavLink>
        ))}
      </nav>
      <div className={s.sag}>
        <SaglikSayaclari />
        <button className={s.dugme} disabled title="Taslak modu H4'te (17–23 Aralık) gelecek">Taslak modu</button>
        <button className={s.ikon} disabled aria-label="Ayarlar (H4'te gelecek)" title="Ayarlar H4'te gelecek">⚙</button>
      </div>
    </header>
  )
}

// Uygulamanın iskeleti ve yönlendirme (react-router, ADR-026 K6).
//   /                     → son açılan kampüsün (yoksa ilk kampüsün) varsayılan sekmesi
//   /:kampus              → o kampüsün varsayılan sekmesi
//   /:kampus/:sekme       → üst çubuk + sağlık şeridi + sekmenin ekranı
// Simülasyon durumu iskeletin içindedir: sekme değişince korunur, kampüs değişince sıfırlanır.
import { Navigate, Route, Routes, useParams } from 'react-router'
import { useKampusler } from './api/sorgular.js'
import { hataGosterimi } from './alan/hata_esleme.js'
import { SEKMELER, VARSAYILAN_SEKME, acilisKampusu } from './alan/sekmeler.js'
import { sonKampusuOku } from './durum/kampus.js'
import { OnaySaglayici } from './durum/Onay.jsx'
import { SimulasyonSaglayici } from './durum/Simulasyon.jsx'
import BildirimListesi from './bilesenler/BildirimListesi.jsx'
import SaglikSeridi from './bilesenler/SaglikSeridi.jsx'
import SimulasyonSeridi from './bilesenler/SimulasyonSeridi.jsx'
import UstCubuk from './bilesenler/UstCubuk.jsx'
import Yakinda from './bilesenler/Yakinda.jsx'
import GorunumDuzeni from './ekranlar/GorunumDuzeni.jsx'
import Mantiksal from './ekranlar/Mantiksal/Mantiksal.jsx'
import Analiz from './ekranlar/Analiz/Analiz.jsx'
import Katalog from './ekranlar/Katalog/Katalog.jsx'
import Uyarilar from './ekranlar/Uyarilar/Uyarilar.jsx'
import s from './App.module.css'

function IlkKampuseGit() {
  const { data, error, isPending } = useKampusler()
  if (isPending) return <div className={s.ortada}>Kampüsler yükleniyor…</div>
  if (error) {
    const g = hataGosterimi(error)
    return <div className={s.ortada} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div>
  }
  if (!data.length) return <div className={s.ortada}>Henüz kampüs yok. API'de POST /api/kampusler ile ekleyin.</div>
  return <Navigate to={`/${acilisKampusu(data, sonKampusuOku())}/${VARSAYILAN_SEKME}`} replace />
}

function Ekran() {
  const { sekme } = useParams()
  if (sekme === 'harita') return <GorunumDuzeni key="2B" gorunum="2B" />
  if (sekme === '3b') return <GorunumDuzeni key="3B" gorunum="3B" />
  if (sekme === 'mantiksal') return <Mantiksal />
  if (sekme === 'uyarilar') return <Uyarilar />
  if (sekme === 'katalog') return <Katalog />
  if (sekme === 'analiz') return <Analiz />
  const t = SEKMELER.find((x) => x.yol === sekme)
  if (!t) return <Navigate to={`../${VARSAYILAN_SEKME}`} replace />
  return <Yakinda sekme={t} />
}

function Iskelet() {
  return (
    <SimulasyonSaglayici>
      <OnaySaglayici>
      <div className={s.iskelet}>
        <UstCubuk />
        <p className={s.darEkran} role="note">Bu uygulama en az 1024 px genişlikte en iyi görünür.</p>
        <SaglikSeridi />
        <SimulasyonSeridi />
        {/* Bildirimler içeriğin üstünde, görünüm alanında ortada (P6b): sağ paneli, lejantı ve atfı örtmez */}
        <main className={s.icerik}><Ekran /><BildirimListesi /></main>
      </div>
      </OnaySaglayici>
    </SimulasyonSaglayici>
  )
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<IlkKampuseGit />} />
      <Route path="/:kampus" element={<Navigate to={VARSAYILAN_SEKME} replace />} />
      <Route path="/:kampus/:sekme" element={<Iskelet />} />
    </Routes>
  )
}

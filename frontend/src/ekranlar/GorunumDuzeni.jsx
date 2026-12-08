// Harita (2B) ve 3B ekranlarının ortak düzeni: solda görünüm, sağda BinaPaneli.
// Veri buradan istenir (Query önbelleği sayesinde iki ekran arasında geçişte tekrar indirilmez);
// kampüse özgü bilgiler veriden türetilir (alan/kampus_turetme.js), görünümlere hazır verilir.
import { useMemo, useState } from 'react'
import { useBaglantilar, useBinalar, useBinaSekilleri, useCihazlar, useTumBaglantilar } from '../api/sorgular.js'
import { hataGosterimi } from '../alan/hata_esleme.js'
import { seciliBinasi } from '../alan/secim.js'
import { simulasyonAktif } from '../alan/simulasyon.js'
import { binalarinMerkezi, kameraKumeleri, omurgaHatlari, omurgaRenkleri, veriMerkeziBinasi } from '../alan/kampus_turetme.js'
import { useKampus, useSecili } from '../durum/kampus.js'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import BinaPaneli from '../bilesenler/BinaPaneli.jsx'
import Harita2B from './Harita/Harita2B.jsx'
import Sahne3B from './Sahne3B/Sahne3B.jsx'
import s from './GorunumDuzeni.module.css'

export default function GorunumDuzeni({ gorunum }) {
  const kampus = useKampus()
  const [seciliKod, setSecili] = useSecili()
  const sim = useSimulasyon()
  // Dar ekranda görünüme yer açmak için yan panel kapatılabilir (7 Aralık, genişlik bulgusu)
  const [panelAcik, setPanelAcik] = useState(true)

  const qBinalar = useBinalar(kampus)
  const qCihazlar = useCihazlar(kampus)
  const qBaglantilar = useBaglantilar(kampus)
  const qSekiller = useBinaSekilleri(kampus)
  const qTumBaglantilar = useTumBaglantilar(kampus, { yalnizOnbellek: true })
  const sorgular = [qBinalar, qCihazlar, qBaglantilar, ...(gorunum === '3B' ? [qSekiller] : [])]
  const hata = sorgular.find((q) => q.error)?.error
  const yukleniyor = sorgular.some((q) => q.isPending)

  const binalar = qBinalar.data ?? []
  const cihazlar = qCihazlar.data ?? []
  const baglantilar = qBaglantilar.data ?? []

  // Seçim üç görünümde ortaktır. Mantıksal'da bir cihaz ya da kablo seçiliyse Harita ve 3B onun binasını gösterir.
  const secili = useMemo(() => seciliBinasi(seciliKod, binalar, cihazlar, qTumBaglantilar.data),
    [seciliKod, binalar, cihazlar, qTumBaglantilar.data])

  const turetilmis = useMemo(() => ({
    veriMerkezi: veriMerkeziBinasi(binalar),
    omurgaRenk: omurgaRenkleri(binalar, cihazlar),
    kameraKumeleri: kameraKumeleri(binalar),
    merkez: binalarinMerkezi(binalar),
    hatlar: omurgaHatlari(binalar, cihazlar, baglantilar),
    binaYeri: Object.fromEntries(binalar.map((b) => [b.kod, [b.enlem, b.boylam]])),
  }), [binalar, cihazlar, baglantilar])

  // Senaryo hesabının hatası (ör. bilinmeyen cihaz kodu: 400) artık simülasyon şeridinde bildirilir (her sekmede, bir kez)

  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={s.hata} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div>
  }
  if (yukleniyor) return <div className={s.yukleniyor}>Veriler yükleniyor…</div>

  const ortak = {
    binalar, hatlar: turetilmis.hatlar, kopan: sim.kopan, secili, setSecili,
    toggleKopan: sim.hatDegistir, durum: sim.binaDurumu, veriMerkezi: turetilmis.veriMerkezi,
    // P4: simülasyonda etkilenmeyen binalar sönük, devreye giren yedek hatlar vurgulu (yanıttan, hesap yok)
    simAktif: simulasyonAktif(sim), yedekHatlar: sim.sonuc?.devreye_giren_yedekler ?? [],
  }
  return (
    <div className={s.duzen}>
      <div className={s.gorunum}>
        {gorunum === '3B'
          ? <Sahne3B {...ortak} binaSekilleri={qSekiller.data} omurgaRenk={turetilmis.omurgaRenk}
              kameraKumeleri={turetilmis.kameraKumeleri} />
          : <Harita2B {...ortak} binaYeri={turetilmis.binaYeri} merkez={turetilmis.merkez} />}
        <button className={s.panelDugme} onClick={() => setPanelAcik((a) => !a)} aria-expanded={panelAcik}
          aria-label={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'} title={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'}>
          {panelAcik ? '›' : '‹'}
        </button>
      </div>
      {panelAcik && <BinaPaneli binalar={binalar} cihazlar={cihazlar} gorunum={gorunum} secili={secili} />}
    </div>
  )
}

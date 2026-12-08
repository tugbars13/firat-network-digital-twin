// Uyarılar ekranı (H3 P6b, docs/arayuz_tasarimi.md 4.3): kampüsün ŞU ANKİ bütün tasarım bulguları.
//
// Veri: GET /uyarilar (kural, seviye, oge, mesaj, ipucu; alan/kurallar.py). Ekran hiçbir kuralı hesaplamaz:
// gruplar, filtreler ve "Göster" adresi alan/uyarilar.js'te, saf fonksiyonlarla. Liste her yazmadan sonra kendiliğinden
// yenilenir (durum/yazma.js kampüsün sorgularını geçersiz kılar).
// Simülasyon açıkken bile liste gerçek (kayıtlı) tasarımı gösterir: simülasyon veriyi değiştirmez ve /uyarilar onu bilmez.
import { useMemo, useState } from 'react'
import { Link } from 'react-router'
import { useBinalar, useCihazlar, useTumBaglantilar, useUyarilar } from '../../api/sorgular.js'
import { hataGosterimi } from '../../alan/hata_esleme.js'
import { simulasyonAktif } from '../../alan/simulasyon.js'
import {
  BOS_FILTRE, filtrele, filtreVarMi, gosterAdresi, grupla, secenekler, seviyeAdi, uyariSatirlari,
} from '../../alan/uyarilar.js'
import { useKampus } from '../../durum/kampus.js'
import { useSimulasyon } from '../../durum/Simulasyon.jsx'
import s from './Uyarilar.module.css'

const SEVIYE_SINIFI = { GECERSIZ: s.hata, CAKISMA: s.hata, UYARI: s.uyari }

function Satir({ u, kampus }) {
  const [acik, setAcik] = useState(false)
  const adres = gosterAdresi(kampus, u)
  const ipucuId = `ipucu-${u.anahtar}`
  return (
    <li className={s.satir} data-testid="uyari-satiri">
      <div className={s.satirUst}>
        <span className={`${s.nokta} ${SEVIYE_SINIFI[u.seviye] ?? ''}`} title={seviyeAdi(u.seviye)} aria-hidden="true" />
        <p className={s.mesaj}>{u.mesaj}</p>
        {u.bina && u.bina !== u.oge && <span className={s.bina} title="Öğenin binası">{u.bina}</span>}
        <div className={s.eylemler}>
          <button type="button" className={s.ikincil} aria-expanded={acik} aria-controls={ipucuId}
            onClick={() => setAcik((a) => !a)}>Nasıl düzeltirim?</button>
          {adres
            ? <Link className={s.birincil} to={adres} aria-label={`${u.oge} öğesini göster`}>Göster</Link>
            : <span className={s.pasif} title="Bu öğe listelerde bulunamadı">Göster</span>}
        </div>
      </div>
      {acik && <p id={ipucuId} className={s.ipucu}><b>Nasıl düzeltirim?</b> {u.ipucu || 'Bu kural için ipucu yok.'}</p>}
    </li>
  )
}

function Grup({ g, kampus }) {
  const [acik, setAcik] = useState(true)
  return (
    <section className={s.grup} aria-label={`${g.ad}: ${g.uyarilar.length}`}>
      <h3 className={s.grupBaslik}>
        <button type="button" aria-expanded={acik} onClick={() => setAcik((a) => !a)}>
          <span className={s.ok} aria-hidden="true">{acik ? '▾' : '▸'}</span>
          <span className={`${s.nokta} ${SEVIYE_SINIFI[g.seviye] ?? ''}`} aria-hidden="true" />
          <span className={s.grupAd}>{g.ad}</span>
          <code className={s.kuralKod}>{g.kural}</code>
          <span className={s.sayi} data-testid="grup-sayisi">{g.uyarilar.length}</span>
        </button>
      </h3>
      {acik && <ul className={s.liste}>{g.uyarilar.map((u) => <Satir key={u.anahtar} u={u} kampus={kampus} />)}</ul>}
    </section>
  )
}

function Secim({ etiket, deger, onChange, children }) {
  return (
    <label className={s.filtre}>
      <span>{etiket}</span>
      <select value={deger} onChange={(e) => onChange(e.target.value)}>{children}</select>
    </label>
  )
}

export default function Uyarilar() {
  const kampus = useKampus()
  const sim = useSimulasyon()
  const uyarilar = useUyarilar(kampus)
  const binalar = useBinalar(kampus)
  const cihazlar = useCihazlar(kampus)
  const baglantilar = useTumBaglantilar(kampus)         // SPOF bir kablo olabilir: türü ve binası için
  const [f, setF] = useState(BOS_FILTRE)

  const satirlar = useMemo(() => (uyarilar.data && binalar.data && cihazlar.data
    ? uyariSatirlari(uyarilar.data.uyarilar, binalar.data, cihazlar.data, baglantilar.data ?? [])
    : null), [uyarilar.data, binalar.data, cihazlar.data, baglantilar.data])
  const secenek = useMemo(() => (satirlar ? secenekler(satirlar) : null), [satirlar])
  const gruplar = useMemo(() => (satirlar ? grupla(filtrele(satirlar, f)) : []), [satirlar, f])

  const hata = uyarilar.error ?? binalar.error ?? cihazlar.error
  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={s.ekran}><div className={s.hataKutusu} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div></div>
  }
  if (!satirlar) return <div className={s.ekran}><p className={s.bilgi}>Uyarılar yükleniyor…</p></div>

  const degistir = (alan) => (deger) => setF((x) => ({ ...x, [alan]: deger }))
  const gorunen = gruplar.reduce((t, g) => t + g.uyarilar.length, 0)

  return (
    <div className={s.ekran}>
      <div className={s.icerik}>
        <header className={s.baslik}>
          <h2>Uyarılar</h2>
          <p className={s.altBaslik}>Kampüsün şu anki tasarım bulguları · sentetik veri</p>
        </header>

        {simulasyonAktif(sim) && (
          <p className={s.simNotu} role="note" data-testid="uyari-sim-notu">
            Simülasyon açık: bu liste simülasyonu değil, kayıtlı (gerçek) tasarımı gösterir. Simülasyonun etkisi
            Mantıksal ve Harita'da.
          </p>
        )}

        {satirlar.length === 0 ? (
          <div className={s.temiz} role="status" data-testid="uyari-yok">
            <span aria-hidden="true">✓</span>
            <div><b>Uyarı yok.</b> Tasarım şu an bütün kurallara uyuyor.</div>
          </div>
        ) : (
          <>
            <div className={s.filtreler} role="search" aria-label="Uyarı filtreleri">
              <Secim etiket="Kural" deger={f.kural} onChange={degistir('kural')}>
                <option value="">Bütün kurallar ({satirlar.length})</option>
                {secenek.kurallar.map((k) => <option key={k.kod} value={k.kod}>{k.ad} ({k.sayi})</option>)}
              </Secim>
              <Secim etiket="Bina" deger={f.bina} onChange={degistir('bina')}>
                <option value="">Bütün binalar</option>
                {secenek.binalar.map((b) => <option key={b} value={b}>{b}</option>)}
              </Secim>
              <Secim etiket="Önem" deger={f.seviye} onChange={degistir('seviye')}>
                <option value="">Hepsi</option>
                {secenek.seviyeler.map((x) => <option key={x.kod} value={x.kod} title={x.aciklama}>{x.ad}</option>)}
              </Secim>
              <label className={`${s.filtre} ${s.arama}`}>
                <span>Kod ara</span>
                <input type="search" value={f.arama} placeholder="ör. MUH-DS01, L0047, ECZ"
                  onChange={(e) => degistir('arama')(e.target.value)} />
              </label>
              {filtreVarMi(f) && <button type="button" className={s.ikincil} onClick={() => setF(BOS_FILTRE)}>Filtreleri temizle</button>}
            </div>
            <p className={s.bilgi} role="status" data-testid="uyari-sayimi">
              {filtreVarMi(f) ? `${satirlar.length} uyarıdan ${gorunen} tanesi gösteriliyor` : `${satirlar.length} uyarı, ${gruplar.length} kural`}
            </p>
            {gruplar.length === 0
              ? <p className={s.bilgi}>Filtreye uyan uyarı yok.</p>
              : gruplar.map((g) => <Grup key={g.kural} g={g} kampus={kampus} />)}
          </>
        )}
      </div>
    </div>
  )
}

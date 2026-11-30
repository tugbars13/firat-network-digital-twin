import { useCallback, useEffect, useMemo, useState } from 'react'
import { api } from './api.js'
import Harita2B from './Harita2B.jsx'
import Sahne3B from './Sahne3B.jsx'
import { DURUM_RENK, DURUM_AD, TUR_AD, HAZIR, VARSAYILAN_KAMPUS } from './sabitler.js'

export default function App() {
  const kampus = VARSAYILAN_KAMPUS
  const [gorunum, setGorunum] = useState('3B') // '3B' | '2B' — danışmanın beklediği varsayılan görünüm 3B
  const [binalar, setBinalar] = useState([])
  const [cihazlar, setCihazlar] = useState([])
  const [baglantilar, setBaglantilar] = useState([])
  const [binaSekilleri, setBinaSekilleri] = useState(null)
  const [arizali, setArizali] = useState([])
  const [kopan, setKopan] = useState([])
  const [sonuc, setSonuc] = useState(null)
  const [secili, setSecili] = useState(null)
  const [hata, setHata] = useState(null)

  useEffect(() => {
    Promise.all([api.binalar(kampus), api.cihazlar(kampus), api.baglantilar(kampus), api.binaSekilleri(kampus)])
      .then(([b, c, l, s]) => { setBinalar(b); setCihazlar(c); setBaglantilar(l); setBinaSekilleri(s) })
      // e.durum varsa backend yanıt verdi ama hata döndü (ör. 503: veritabanı kapalı); mesajı backend'den gelir
      .catch((e) => setHata(e.durum ? e.message
        : 'Backend\'e ulaşılamadı. Başka bir terminalde "uvicorn backend.app.main:app --reload" çalışıyor mu?'))
  }, [kampus])

  useEffect(() => {
    api.senaryo(kampus, arizali, kopan).then(setSonuc).catch(() => {})
  }, [kampus, arizali, kopan])

  const binaYeri = useMemo(() => Object.fromEntries(binalar.map((b) => [b.kod, [b.enlem, b.boylam]])), [binalar])
  const cihazBina = useMemo(() => Object.fromEntries(cihazlar.map((d) => [d.device_id, d.building_id])), [cihazlar])

  // Haritada/sahnede yalnızca iki farklı binayı birleştiren omurga hatları çizilir
  const hatlar = useMemo(() => baglantilar
    .map((l) => ({ ...l, a: cihazBina[l.source_device], b: cihazBina[l.target_device] }))
    .filter((l) => l.a && l.b && l.a !== l.b && binaYeri[l.a] && binaYeri[l.b]), [baglantilar, cihazBina, binaYeri])

  const toggle = (liste, set, id) => set(liste.includes(id) ? liste.filter((x) => x !== id) : [...liste, id])
  const toggleKopan = (id) => toggle(kopan, setKopan, id)
  const sifirla = () => { setArizali([]); setKopan([]) }
  // useCallback: Sahne3B'deki bina geometrisi hesaplaması buna bağlı; kararsız referans
  // her render'da gereksiz yeniden hesaba (ve kamera uçuşunun yanlışlıkla tetiklenmesine) yol açar
  const durum = useCallback((kod) => sonuc?.bina_durumu?.[kod] ?? 'ayakta', [sonuc])
  const bina = binalar.find((b) => b.kod === secili)
  const binaCihazlari = cihazlar.filter((d) => d.building_id === secili && d.device_type !== 'AP')

  if (hata) return <div className="hata">{hata}</div>

  return (
    <div className="duzen">
      <div className="harita-kapsayici">
        {gorunum === '3B' ? (
          <Sahne3B
            binalar={binalar} hatlar={hatlar} binaSekilleri={binaSekilleri}
            kopan={kopan} secili={secili} setSecili={setSecili} toggleKopan={toggleKopan} durum={durum}
          />
        ) : (
          <Harita2B
            binalar={binalar} hatlar={hatlar} binaYeri={binaYeri}
            kopan={kopan} secili={secili} setSecili={setSecili} toggleKopan={toggleKopan} durum={durum}
          />
        )}
        <div className="gorunum-degistir">
          <button className={gorunum === '3B' ? 'aktif' : ''} onClick={() => setGorunum('3B')}>3B</button>
          <button className={gorunum === '2B' ? 'aktif' : ''} onClick={() => setGorunum('2B')}>2B</button>
        </div>
      </div>

      <aside className="panel">
        <header>
          <h1>Kampüs Ağı Dijital İkizi</h1>
          <span className="rozet">Sentetik veri</span>
        </header>

        <section className="kartlar">
          <div className="kart"><b>{sonuc?.cevrimdisi_binalar.length ?? 0}</b><span>çevrimdışı bina</span></div>
          <div className="kart"><b>{sonuc?.kismi_binalar.length ?? 0}</b><span>kısmi etkilenen</span></div>
          <div className="kart"><b>{sonuc?.kaybedilen_ap ?? 0}</b><span>kaybedilen AP</span></div>
        </section>

        <section>
          <h2>Arıza senaryosu</h2>
          {arizali.length === 0 && kopan.length === 0 && (
            <p className="ipucu">{gorunum === '3B' ? 'Sahnede bir hatta tıklayarak kopar, bir binaya tıklayarak cihazlarını gör.' : 'Haritada bir hatta tıklayarak kopar, bir binaya tıklayarak cihazlarını gör.'} Ya da hazır bir senaryo seç:</p>
          )}
          <div className="cipler">
            {arizali.map((id) => <button key={id} className="cip" onClick={() => toggle(arizali, setArizali, id)}>⚠ {id} ✕</button>)}
            {kopan.map((id) => <button key={id} className="cip hat" onClick={() => toggleKopan(id)}>✂ {id} ✕</button>)}
          </div>
          {(arizali.length > 0 || kopan.length > 0) ? (
            <button className="dugme ikincil" onClick={sifirla}>Hepsini onar</button>
          ) : (
            <div className="hazirlar">
              {HAZIR.map((h) => (
                <button key={h.ad} className="dugme ikincil" onClick={() => { setArizali(h.cihaz); setKopan(h.hat) }}>{h.ad}</button>
              ))}
            </div>
          )}
          {sonuc?.cevrimdisi_binalar.length > 0 && (
            <p className="sonuc">Çevrimdışı: <b>{sonuc.cevrimdisi_binalar.join(', ')}</b></p>
          )}
        </section>

        {bina && (
          <section>
            <h2>{bina.ad}</h2>
            <p className="durum" style={{ color: DURUM_RENK[durum(bina.kod)] }}>● {DURUM_AD[durum(bina.kod)]}</p>
            <dl>
              <dt>Kod</dt><dd>{bina.kod}</dd>
              <dt>Bölge</dt><dd>{bina.bolge}</dd>
              <dt>Kat</dt><dd>{bina.kat}</dd>
              <dt>Kullanıcı</dt><dd>{bina.kullanici}</dd>
              <dt>Wi-Fi (AP)</dt><dd>{bina.ap}</dd>
              <dt>Switch</dt><dd>{bina.switch}</dd>
              <dt>Yedek hat</dt><dd>{bina.yedek_hat ? 'Var' : 'Yok'}</dd>
            </dl>
            <h3>Cihazlar</h3>
            <ul className="cihazlar">
              {binaCihazlari.map((d) => {
                const a = arizali.includes(d.device_id)
                return (
                  <li key={d.device_id}>
                    <span><b>{d.device_id}</b><small>{TUR_AD[d.device_type]}{d.floor ? ` · ${d.floor}. kat` : ''}</small></span>
                    <button className={a ? 'dugme' : 'dugme ikincil'} onClick={() => toggle(arizali, setArizali, d.device_id)}>
                      {a ? 'Onar' : 'Arızalı yap'}
                    </button>
                  </li>
                )
              })}
            </ul>
          </section>
        )}
        <footer>Bütün veriler sentetiktir; Fırat Üniversitesi'nin gerçek ağ altyapısını göstermez. Bina konumları kamuya açık haritalardan alınmıştır.</footer>
      </aside>
    </div>
  )
}

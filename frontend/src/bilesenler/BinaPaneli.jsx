// Harita ve 3B ekranlarının yan paneli (P1 öncesinde App.jsx içindeydi; içerik aynı, yeri ve stili değişti):
// arıza senaryosu özeti, hazır senaryolar (artık veriden: alan/kampus_turetme.js), seçili binanın bilgisi
// ve cihazları ("Arızalı yap"). Simülasyon gerçek veriyi değiştirmez (durum/Simulasyon.jsx).
import { useMemo } from 'react'
import { hazirSenaryolar } from '../alan/kampus_turetme.js'
import { DURUM_AD, TUR_AD } from '../alan/etiketler.js'
import { useSecili } from '../durum/kampus.js'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import s from './BinaPaneli.module.css'

export default function BinaPaneli({ binalar, cihazlar, gorunum }) {
  const [secili] = useSecili()
  const sim = useSimulasyon()
  const { sonuc, arizali, kopan } = sim
  const hazirlar = useMemo(() => hazirSenaryolar(cihazlar), [cihazlar])
  const bina = binalar.find((b) => b.kod === secili)
  const binaCihazlari = cihazlar.filter((d) => d.bina === secili && d.tur !== 'AP')
  const bos = arizali.length === 0 && kopan.length === 0

  return (
    <aside className={s.panel} aria-label="Arıza senaryosu ve bina bilgisi">
      <section className={s.kartlar}>
        <div className={s.kart}><b>{sonuc?.cevrimdisi_binalar.length ?? 0}</b><span>çevrimdışı bina</span></div>
        <div className={s.kart}><b>{sonuc?.kismi_binalar.length ?? 0}</b><span>kısmi etkilenen</span></div>
        <div className={s.kart}><b>{sonuc?.kaybedilen_ap ?? 0}</b><span>kaybedilen AP</span></div>
      </section>

      <section>
        <h2>Arıza senaryosu</h2>
        {bos && (
          <p className={s.ipucu}>
            {gorunum === '3B' ? 'Sahnede' : 'Haritada'} bir hatta tıklayarak kopar, bir binaya tıklayarak cihazlarını gör.
            Ya da hazır bir senaryo seç:
          </p>
        )}
        <div className={s.cipler}>
          {arizali.map((id) => <button key={id} className={s.cip} onClick={() => sim.cihazDegistir(id)}>⚠ <code>{id}</code> ✕</button>)}
          {kopan.map((id) => <button key={id} className={`${s.cip} ${s.hat}`} onClick={() => sim.hatDegistir(id)}>✂ <code>{id}</code> ✕</button>)}
        </div>
        {!bos ? (
          <button className={s.ikincil} onClick={sim.sifirla}>Hepsini onar</button>
        ) : (
          <div className={s.hazirlar}>
            {hazirlar.map((h) => <button key={h.ad} className={s.ikincil} onClick={() => sim.senaryoUygula(h)}>{h.ad}</button>)}
          </div>
        )}
        {sonuc?.cevrimdisi_binalar.length > 0 && (
          <p className={s.sonuc}>Çevrimdışı: <b>{sonuc.cevrimdisi_binalar.join(', ')}</b></p>
        )}
      </section>

      {bina && (
        <section>
          <h2>{bina.ad}</h2>
          <p className={`${s.durum} ${s[sim.binaDurumu(bina.kod)]}`}>● {DURUM_AD[sim.binaDurumu(bina.kod)]}</p>
          <dl className={s.bilgi}>
            <dt>Kod</dt><dd><code>{bina.kod}</code></dd>
            <dt>Bölge</dt><dd>{bina.bolge}</dd>
            <dt>Kat</dt><dd>{bina.kat}</dd>
            <dt>Kullanıcı</dt><dd>{bina.kullanici}</dd>
            <dt>Wi-Fi (AP)</dt><dd>{bina.ap}</dd>
            <dt>Switch</dt><dd>{bina.switch}</dd>
            <dt>Yedek hat</dt><dd>{bina.yedek_hat ? 'Var' : 'Yok'}</dd>
          </dl>
          <h3>Cihazlar</h3>
          <ul className={s.cihazlar}>
            {binaCihazlari.map((d) => {
              const a = arizali.includes(d.kod)
              return (
                <li key={d.kod}>
                  <span><code>{d.kod}</code><small>{TUR_AD[d.tur]}{d.kat ? ` · ${d.kat}. kat` : ''}</small></span>
                  <button className={a ? s.birincil : s.ikincil} onClick={() => sim.cihazDegistir(d.kod)}>
                    {a ? 'Onar' : 'Arızalı yap'}
                  </button>
                </li>
              )
            })}
          </ul>
        </section>
      )}
      <footer className={s.not}>
        Bütün veriler sentetiktir; gerçek bir ağ altyapısını göstermez. Bina konumları kamuya açık haritalardan alınmıştır.
      </footer>
    </aside>
  )
}

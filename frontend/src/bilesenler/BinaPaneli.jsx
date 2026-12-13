// Harita ve 3B ekranlarının yan paneli (P1 öncesinde App.jsx içindeydi; içerik aynı, yeri ve stili değişti):
// arıza senaryosu özeti, hazır senaryolar (artık veriden: alan/kampus_turetme.js), seçili binanın bilgisi
// ve cihazları ("Arızalı yap"). Simülasyon gerçek veriyi değiştirmez (durum/Simulasyon.jsx).
import { useMemo } from 'react'
import { Link } from 'react-router'
import { hazirSenaryolar } from '../alan/kampus_turetme.js'
import { DURUM_AD, TUR_AD } from '../alan/etiketler.js'
import { useKampus } from '../durum/kampus.js'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import s from './BinaPaneli.module.css'

// Ad kaynağının ekrandaki adı (ADR-035); bilinmeyen değer olduğu gibi gösterilir (ör. "Meta (Overture yerleri)")
const AD_KAYNAGI_AD = { 'varsayılan': 'yok (Bina N verildi)', elle: 'elle girildi' }

// P5: yazilabilir iken seçili binada "Düzenle" (ad, tür, kat, kullanıcı), "Taşı" (sürükleme) ve "Sil" (boşsa kısa onay,
// içi doluysa 409 → silinecekler listesiyle onay). Proje kuralı (Tuğba, 8 Aralık): düzenleme yalnız 2B'de, 3B görüntülemedir.
// 3B'de yazma düğmeleri yoktur; yerine aynı seçimle Harita'yı açan "Harita'da düzenle" bağlantısı vardır. ("Arızalı yap"
// yazma değil simülasyondur, 3B'de de kalır.)
export default function BinaPaneli({ binalar, cihazlar, gorunum, secili, sekilKaynagi = {}, yazilabilir = false, tasiniyor = null,
  onTasi = () => {}, onSil = () => {}, onDuzenle = () => {} }) {
  const sim = useSimulasyon()
  const kampus = useKampus()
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
          {bina.ag_kapsaminda === false
            ? <p className={s.durum}>○ Ağ kapsamı dışında · analiz uyarılarına girmez</p>
            : <p className={`${s.durum} ${s[sim.binaDurumu(bina.kod)]}`}>● {DURUM_AD[sim.binaDurumu(bina.kod)]}</p>}
          {/* Eylemler başlığın altında: yazmadan sonra sağ alttaki bildirim (uyarı listesiyle uzun) onları örtmesin */}
          {yazilabilir && gorunum === '3B' && (
            <p className={s.eylemler}>
              <Link className={s.ikincil} to={`/${kampus}/harita?secili=${encodeURIComponent(bina.kod)}`}>Harita'da düzenle</Link>
            </p>
          )}
          {yazilabilir && gorunum !== '3B' && (
            <div className={s.eylemler}>
              <button className={s.ikincil} onClick={() => onDuzenle(bina.kod)}>Düzenle</button>
              <button className={s.ikincil} onClick={() => onTasi(bina.kod)} disabled={tasiniyor === bina.kod}>
                {tasiniyor === bina.kod ? 'Taşınıyor…' : 'Taşı'}
              </button>
              <button className={`${s.ikincil} ${s.tehlike}`} onClick={() => onSil(bina.kod)}>Sil</button>
            </div>
          )}
          <dl className={s.bilgi}>
            <dt>Kod</dt><dd><code>{bina.kod}</code></dd>
            <dt>Bölge</dt><dd>{bina.bolge}</dd>
            <dt>Kat</dt><dd>{bina.kat}</dd>
            <dt>Kullanıcı</dt><dd>{bina.kullanici}</dd>
            <dt>Wi-Fi (AP)</dt><dd>{bina.ap}</dd>
            <dt>Switch</dt><dd>{bina.switch}</dd>
            <dt>Yedek hat</dt><dd>{bina.yedek_hat ? 'Var' : 'Yok'}</dd>
            <dt>Ağ kapsamı</dt><dd>{bina.ag_kapsaminda === false ? 'Kapsam dışı' : 'Kapsamda'}</dd>
            {bina.ad_kaynagi && <><dt>Ad kaynağı</dt><dd>{AD_KAYNAGI_AD[bina.ad_kaynagi] ?? bina.ad_kaynagi}</dd></>}
            <dt>Şekil kaynağı</dt><dd>{sekilKaynagi[bina.kod] ?? 'şekil yok (kutu)'}</dd>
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

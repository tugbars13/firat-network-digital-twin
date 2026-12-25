// Harita ve 3B ekranlarının yan paneli (P1 öncesinde App.jsx içindeydi; içerik aynı, yeri ve stili değişti):
// arıza senaryosu özeti, hazır senaryolar (artık veriden: alan/kampus_turetme.js), seçili binanın bilgisi
// ve cihazları ("Arızalı yap"). Simülasyon gerçek veriyi değiştirmez (durum/Simulasyon.jsx).
import { useMemo } from 'react'
import { Link } from 'react-router'
import { adsizMi } from '../alan/bina_adi.js'
import { hazirSenaryolar } from '../alan/kampus_turetme.js'
import { BAGLANTI_TUR_AD, DURUM_AD, TUR_AD } from '../alan/etiketler.js'
import { simulasyonAktif } from '../alan/simulasyon.js'
import { useKampus } from '../durum/kampus.js'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import s from './BinaPaneli.module.css'

// Ad kaynağının ekrandaki adı (ADR-035); bilinmeyen değer olduğu gibi gösterilir (ör. "Meta (Overture yerleri)")
const AD_KAYNAGI_AD = { 'varsayılan': 'yok (açık veride adı yok)', elle: 'elle girildi' }

// P5: yazilabilir iken seçili binada "Düzenle" (ad, tür, kat, kullanıcı), "Taşı" (sürükleme) ve "Sil" (boşsa kısa onay,
// içi doluysa 409 → silinecekler listesiyle onay). Proje kuralı (Tuğba, 8 Aralık): düzenleme yalnız 2B'de, 3B görüntülemedir.
// 3B'de yazma düğmeleri yoktur; yerine aynı seçimle Harita'yı açan "Harita'da düzenle" bağlantısı vardır. ("Arızalı yap"
// yazma değil simülasyondur, 3B'de de kalır.)
// Seçili hat (yalnız 3B, 14 Aralık): bilgisi ve simülasyon düğmesi. Mantıksal'daki (P4) SimDugmesi ile aynı dil:
// "Arıza simüle et" (simülasyon kapalı), "Arızaya ekle" (açık; ör. aynı kanaldaki ikinci fiber), "Kabloyu onar" (kopuksa).
// 3B'de hatta tıklamak yalnız seçer; koparma bu düğmeyledir (yanlışlıkla tıklayıp simülasyon başlatılmasın).
function HatBilgisi({ hat, sim }) {
  const kopuk = sim.kopan.includes(hat.kod)
  const etiket = kopuk ? 'Kabloyu onar' : simulasyonAktif(sim) ? 'Arızaya ekle' : 'Arıza simüle et'
  return (
    <section aria-label="Seçili hat">
      <h2><code>{hat.kod}</code></h2>
      <p className={s.durum}>{BAGLANTI_TUR_AD[hat.tur] ?? hat.tur} · {hat.yedek ? 'yedek' : 'birincil'}{kopuk ? ' · kopuk (simülasyon)' : ''}</p>
      <p className={s.eylemler}>
        <button className={kopuk ? s.birincil : s.ikincil} onClick={() => sim.hatDegistir(hat.kod)}
          title="Gerçek veri değişmez; etkisi backend'de hesaplanır (/senaryo)">{etiket}</button>
      </p>
      <dl className={s.bilgi}>
        <dt>Uçlar</dt><dd><code>{hat.kaynak}</code> → <code>{hat.hedef}</code></dd>
        <dt>Binalar</dt><dd>{hat.a} → {hat.b}</dd>
        <dt>Hız</dt><dd>{hat.hiz_gbps ?? '?'} Gbps</dd>
        <dt>Uzunluk</dt><dd>{hat.uzunluk_m ? `~${hat.uzunluk_m} m (tahmini)` : '—'}</dd>
        <dt>Kablo</dt><dd>{hat.kablo_turu ?? '—'}</dd>
      </dl>
    </section>
  )
}

// fiziksel (yalnız 3B, hattı olan bina): {acik, varMi, degistir}; varMi false ise düğme kapalı (güzergâhı hesaplanmamış kampüs)
export default function BinaPaneli({ binalar, cihazlar, gorunum, secili, seciliHat = null, sekilKaynagi = {}, yazilabilir = false, tasiniyor = null,
  fiziksel = null, onTasi = () => {}, onSil = () => {}, onDuzenle = () => {} }) {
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
            {gorunum === '3B'
              ? 'Sahnede bir hatta tıklayarak seç (koparmak için paneldeki "Arıza simüle et"), bir binaya tıklayarak cihazlarını gör.'
              : 'Haritada bir hatta tıklayarak kopar, bir binaya tıklayarak cihazlarını gör.'}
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

      {seciliHat && <HatBilgisi hat={seciliHat} sim={sim} />}

      {bina && (
        <section>
          <h2>{bina.ad}</h2>
          {adsizMi(bina) && <p className={s.sistemKodu}>sistem kodu {bina.kod}</p>}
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
          {fiziksel && (
            <p className={s.eylemler}>
              <button className={fiziksel.acik ? s.birincil : s.ikincil} aria-pressed={fiziksel.acik} disabled={!fiziksel.varMi} onClick={fiziksel.degistir}
                title={fiziksel.varMi ? 'Bu binanın kabloları yol güzergahı boyunca zeminde gösterilir' : 'Bu kampüste kablo güzergahı hesaplanmamış'}>
                {fiziksel.acik ? 'Fiziksel güzergahı gizle' : 'Fiziksel güzergahı göster'}</button>
            </p>
          )}
          <dl className={s.bilgi}>
            {!adsizMi(bina) && <><dt>Kod</dt><dd><code>{bina.kod}</code></dd></>}
            <dt>Bölge</dt><dd>{bina.bolge}</dd>
            <dt>Kat</dt><dd>{bina.kat}</dd>
            <dt>Kullanıcı</dt><dd>{bina.kullanici}</dd>
            <dt>Wi-Fi (AP)</dt><dd>{bina.ap}</dd>
            <dt>Switch</dt><dd>{bina.switch}</dd>
            <dt>Yedek hat</dt><dd>{bina.yedek_hat ? 'Var' : 'Yok'}</dd>
            <dt>Ağ kapsamı</dt><dd>{bina.ag_kapsaminda === false ? 'Kapsam dışı' : 'Kapsamda'}</dd>
            {bina.ag_bolumu && <><dt>Ağ bölümü</dt><dd>{bina.ag_bolumu}</dd></>}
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

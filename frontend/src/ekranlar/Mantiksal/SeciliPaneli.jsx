// Mantıksal ekranın sağ paneli: seçili öğenin bilgisi. Seçili öğe adreste (?secili=KOD): bina, cihaz ya da bağlantı.
// Cihazda model ve port doluluğu ayrı uçtan gelir (GET cihazlar/{kod}); diğer her şey zaten yüklü listelerden.
// Yazma (P3, yalnız yazılabilir depoda): cihaz düzenle / sil, kablo rolünü değiştir / sil. Kural hesabı yok:
// "bu kablonun rolü değişir mi", "silinince ne kopar" backend'in yanıtıdır (422 mesajı, 409 listesi, yeni uyarılar).
import { useMemo, useState } from 'react'
import { useCihazDetay } from '../../api/sorgular.js'
import { BAGLANTI_TUR_AD, KABLO_CINS_AD, TUR_AD } from '../../alan/etiketler.js'
import { kabloStili } from '../../alan/yerlesim.js'
import { degisenAlanlar } from '../../alan/yazma.js'
import { simulasyonAktif } from '../../alan/simulasyon.js'
import { useSimulasyon } from '../../durum/Simulasyon.jsx'
import { uclar } from '../../api/uclar.js'
import { useYazma } from '../../durum/yazma.js'
import CihazFormu from '../../bilesenler/CihazFormu.jsx'
import { useKampus, useSecili } from '../../durum/kampus.js'
import PortCubugu from '../../bilesenler/PortCubugu.jsx'
import p from '../../bilesenler/BinaPaneli.module.css'
import s from './SeciliPaneli.module.css'

function Kod({ kod, sec }) {
  return <button className={s.kodDugme} onClick={() => sec(kod)}><code>{kod}</code></button>
}

function Uyarilar({ liste }) {
  if (!liste.length) return null
  return (
    <section>
      <h3>Uyarılar</h3>
      <ul className={s.uyarilar}>
        {liste.map((u, i) => <li key={i} className={u.kural === 'SPOF' ? s.hata : s.uyari}><b>{u.kural}</b> {u.mesaj}</li>)}
      </ul>
    </section>
  )
}

function Eylemler({ children }) {
  return <div className={s.eylemler}>{children}</div>
}

// Arıza simülasyonu (P4): yazma değildir (gerçek veri değişmez, korunan kampüste de çalışır). Etkisini backend
// /senaryo hesaplar. Simülasyon açıksa ikinci öğe "Arızaya ekle" ile eklenir (ör. aynı kanaldaki iki fiber, SRLG).
function SimDugmesi({ kod, tur }) {
  const sim = useSimulasyon()
  const liste = tur === 'cihaz' ? sim.arizali : sim.kopan
  const icinde = liste.includes(kod)
  const etiket = icinde ? (tur === 'cihaz' ? 'Arızayı kaldır' : 'Kabloyu onar')
    : simulasyonAktif(sim) ? 'Arızaya ekle' : 'Arıza simüle et'
  return (
    <button className={`${p.ikincil} ${s.simDugme}`} onClick={() => (tur === 'cihaz' ? sim.cihazDegistir : sim.hatDegistir)(kod)}
      title="Gerçek veri değişmez; etkisi backend'de hesaplanır (/senaryo)">
      {etiket}
    </button>
  )
}

function CihazBilgisi({ cihaz, bolum, baglantilar, uyarilar, sec, katalog, yazilabilir }) {
  const kampus = useKampus()
  const yaz = useYazma()
  const detay = useCihazDetay(kampus, cihaz.kod)
  const [form, setForm] = useState(null)
  const hatlar = baglantilar.filter((l) => l.kaynak === cihaz.kod || l.hedef === cihaz.kod)
  const eski = { ad: cihaz.ad, kat: cihaz.kat, yonetim_ip: cihaz.yonetim_ip ?? '', model: detay.data?.model ?? '' }
  const kaydet = async (f) => {
    const govde = degisenAlanlar(eski, f)
    if (!Object.keys(govde).length) { setForm(null); return }
    const y = await yaz({ form: 'cihaz-duzenle', baslik: `${cihaz.kod} güncellendi`, istek: () => uclar.cihazGuncelle(kampus, cihaz.kod, govde),
      alanHatasi: (alanlar) => setForm((x) => x && { ...x, alanHatalari: alanlar }) })
    if (y) setForm(null)
  }
  const sil = async () => {
    const y = await yaz({ baslik: `${cihaz.kod} silindi`, istek: () => uclar.cihazSil(kampus, cihaz.kod),
      zincirIstek: () => uclar.cihazSil(kampus, cihaz.kod, true) })
    if (y) sec(cihaz.bina)
  }
  return (
    <>
      <header>
        <h2><code>{cihaz.kod}</code></h2>
        <p className={s.ad}>{cihaz.ad}</p>
      </header>
      <dl className={p.bilgi}>
        <dt>Tür</dt><dd>{TUR_AD[cihaz.tur] ?? cihaz.tur}</dd>
        <dt>Bina</dt><dd><Kod kod={cihaz.bina} sec={sec} /></dd>
        <dt>Kat</dt><dd>{cihaz.kat ?? '—'}</dd>
        <dt>Yönetim IP</dt><dd><code>{cihaz.yonetim_ip ?? '—'}</code></dd>
        {bolum && <><dt>Ağ bölümü</dt><dd>{bolum}</dd></>}
        <dt>Model</dt><dd>{detay.data ? (detay.data.model ?? 'atanmamış') : '…'}</dd>
        <dt>Durum</dt><dd>{cihaz.durum === 'up' ? 'Çalışıyor' : cihaz.durum === 'down' ? 'Çalışmıyor' : cihaz.durum}</dd>
      </dl>
      <Eylemler>
        <SimDugmesi kod={cihaz.kod} tur="cihaz" />
        {yazilabilir && <>
          <button className={p.ikincil} onClick={() => setForm({ alanHatalari: {} })} disabled={detay.isPending}>Düzenle</button>
          <button className={`${p.ikincil} ${s.tehlike}`} onClick={sil}>Sil</button>
        </>}
      </Eylemler>
      {form && (
        <CihazFormu baslik={`${cihaz.kod} düzenle`} tur={cihaz.tur} bina={cihaz.bina} baslangic={eski}
          modeller={katalog.filter((m) => m.tur === cihaz.tur)} alanHatalari={form.alanHatalari}
          onKaydet={kaydet} onVazgec={() => setForm(null)} />
      )}
      <section>
        <h3>Port doluluğu</h3>
        {detay.isPending ? <p className={p.ipucu}>Yükleniyor…</p> : <PortCubugu port={detay.data?.port} />}
      </section>
      <Uyarilar liste={uyarilar.filter((u) => u.oge === cihaz.kod)} />
      <section>
        <h3>Bağlantılar ({hatlar.length})</h3>
        <ul className={s.hatlar}>
          {hatlar.map((l) => {
            const karsi = l.kaynak === cihaz.kod ? l.hedef : l.kaynak
            return (
              <li key={l.kod}>
                <Kod kod={l.kod} sec={sec} /> → <Kod kod={karsi} sec={sec} />
                <span className={s.etiket}>{BAGLANTI_TUR_AD[l.tur] ?? l.tur} · {l.hiz_gbps ?? '?'}G{l.yedek ? ' · yedek' : ''}</span>
              </li>
            )
          })}
        </ul>
      </section>
    </>
  )
}

function BaglantiBilgisi({ hat, uyarilar, sec, yazilabilir }) {
  const kampus = useKampus()
  const yaz = useYazma()
  const stil = kabloStili(hat)
  // Rol değişimi yer değiştirmedir: grubun öteki hattı ters role geçer (backend). Üst hat değilse backend 422 der.
  const rolDegistir = () => yaz({ baslik: `${hat.kod} artık ${hat.yedek ? 'birincil' : 'yedek'}`,
    istek: () => uclar.baglantiGuncelle(kampus, hat.kod, { yedek: !hat.yedek }) })
  const sil = async () => {
    const y = await yaz({ baslik: `${hat.kod} silindi`, istek: () => uclar.baglantiSil(kampus, hat.kod) })
    if (y) sec(null)
  }
  return (
    <>
      <header>
        <h2><code>{hat.kod}</code></h2>
        <p className={s.ad}>{BAGLANTI_TUR_AD[hat.tur] ?? hat.tur} · {hat.yedek ? 'yedek' : 'birincil'}</p>
      </header>
      <dl className={p.bilgi}>
        <dt>Uçlar</dt><dd><Kod kod={hat.kaynak} sec={sec} /> ↔ <Kod kod={hat.hedef} sec={sec} /></dd>
        <dt>Kablo</dt><dd>{hat.kablo_turu ?? KABLO_CINS_AD[stil.cins]}</dd>
        <dt>Hız</dt><dd>{hat.hiz_gbps ?? '?'} Gbps</dd>
        <dt>Uzunluk</dt><dd>{hat.uzunluk_m != null ? `${hat.uzunluk_m} m` : 'bina içi (tanımlanmadı)'}</dd>
        {hat.uzunluk_dayanagi && <><dt>Dayanak</dt><dd className={s.kucuk}>{hat.uzunluk_dayanagi}</dd></>}
        {hat.srlg && <><dt>SRLG</dt><dd><code>{hat.srlg}</code></dd></>}
      </dl>
      <Eylemler>
        <SimDugmesi kod={hat.kod} tur="hat" />
        {yazilabilir && <>
          <button className={p.ikincil} onClick={rolDegistir} title="Birincil ↔ yedek (yalnız üst hatlarda; grubun öteki hattı ters role geçer)">
            {hat.yedek ? 'Birincil yap' : 'Yedek yap'}
          </button>
          <button className={`${p.ikincil} ${s.tehlike}`} onClick={sil}>Sil</button>
        </>}
      </Eylemler>
      <Uyarilar liste={uyarilar.filter((u) => u.oge === hat.kod)} />
    </>
  )
}

function BinaBilgisi({ bina, kod, cihazlar, uyarilar, sec }) {
  const uyeler = cihazlar.filter((c) => c.bina === kod)
  const switchler = uyeler.filter((c) => c.tur !== 'AP')
  const spofSayisi = uyarilar.filter((u) => u.kural === 'SPOF' && uyeler.some((c) => c.kod === u.oge)).length
  return (
    <>
      <header>
        <h2><code>{kod}</code></h2>
        <p className={s.ad}>{bina?.ad ?? 'Kaydı olmayan bina'}</p>
      </header>
      {bina && (
        <dl className={p.bilgi}>
          <dt>Tür</dt><dd>{bina.tur}</dd>
          <dt>Bölge</dt><dd>{bina.bolge ?? '—'}</dd>
          <dt>Kat</dt><dd>{bina.kat ?? '—'}</dd>
          <dt>Kullanıcı</dt><dd>{bina.kullanici ?? '—'}</dd>
          <dt>Cihaz</dt><dd>{switchler.length} switch · {uyeler.length - switchler.length} AP</dd>
          <dt>Yedek hat</dt><dd>{bina.yedek_hat ? 'var' : 'yok'}</dd>
          {bina.ag_bolumu && <><dt>Ağ bölümü</dt><dd>{bina.ag_bolumu}</dd></>}
        </dl>
      )}
      <Uyarilar liste={[
        ...uyarilar.filter((u) => u.oge === kod),
        ...(spofSayisi ? [{ kural: 'SPOF', mesaj: `binada ${spofSayisi} tek hata noktası cihaz var` }] : []),
      ]} />
      {switchler.length > 0 && (
        <section>
          <h3>Switch'ler</h3>
          <div className={s.kodlar}>{switchler.map((c) => <Kod key={c.kod} kod={c.kod} sec={sec} />)}</div>
        </section>
      )}
    </>
  )
}

export default function SeciliPaneli({ binalar, cihazlar, baglantilar, uyarilar, katalog = [], yazilabilir = false }) {
  const [secili, sec] = useSecili()
  const dizin = useMemo(() => ({
    bina: Object.fromEntries(binalar.map((b) => [b.kod, b])),
    cihaz: Object.fromEntries(cihazlar.map((c) => [c.kod, c])),
    hat: Object.fromEntries(baglantilar.map((l) => [l.kod, l])),
  }), [binalar, cihazlar, baglantilar])

  let icerik
  if (secili && dizin.cihaz[secili]) {
    icerik = <CihazBilgisi key={secili} cihaz={dizin.cihaz[secili]} bolum={dizin.bina[dizin.cihaz[secili].bina]?.ag_bolumu} baglantilar={baglantilar} uyarilar={uyarilar} sec={sec}
      katalog={katalog} yazilabilir={yazilabilir} />
  } else if (secili && dizin.hat[secili]) {
    icerik = <BaglantiBilgisi key={secili} hat={dizin.hat[secili]} uyarilar={uyarilar} sec={sec} yazilabilir={yazilabilir} />
  }
  else if (secili && (dizin.bina[secili] || cihazlar.some((c) => c.bina === secili)))
    icerik = <BinaBilgisi bina={dizin.bina[secili]} kod={secili} cihazlar={cihazlar} uyarilar={uyarilar} sec={sec} />
  else {
    icerik = (
      <section>
        <h2>Mantıksal topoloji</h2>
        <p className={p.ipucu}>
          Cihazlar katmanlara göre dizilidir: çekirdek üstte, dağıtım ortada, binalar altta (bölgeler batıdan doğuya).
          Bir binayı ▸ ile açın; bir cihaza, kabloya ya da binaya tıklayarak bilgisini görün.
        </p>
        <dl className={p.bilgi}>
          <dt>Bina</dt><dd>{binalar.length}</dd>
          <dt>Cihaz</dt><dd>{cihazlar.length}</dd>
          <dt>Bağlantı</dt><dd>{baglantilar.length}</dd>
          <dt>SPOF</dt><dd>{uyarilar.filter((u) => u.kural === 'SPOF').length}</dd>
        </dl>
        {secili && <p className={p.ipucu}>“{secili}” bu kampüste bulunamadı.</p>}
      </section>
    )
  }
  return (
    <aside className={`${p.panel} ${s.panel}`} aria-label="Seçili öğe">
      {icerik}
      <p className={s.not}>Bütün veriler sentetiktir; gerçek bir ağ altyapısını göstermez.</p>
    </aside>
  )
}

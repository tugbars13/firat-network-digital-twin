// Analiz panosu (H3 P8b, docs/arayuz_tasarimi.md 4.5): 4 sonuç kartı, bina başına 20:1 grafiği, N-1 tablosu.
//
// Ekran HESAP YAPMAZ: kartlar GET /uyarilar → ozet (üst çubuktaki sayaçlarla aynı kaynak), grafik GET analiz/kapasite
// (oran, aşım, eşik ve dayanağı, sıra), tablo GET analiz/yedeklilik (N-1 sonucu ve sırası). alan/analiz.js yalnız
// çizer (değer → piksel). N-1'de etkisiz satır gizlenmez: soluk + "✓ etkisiz" (karar backend'de: etkisiz alanı). Renk tek başına anlam taşımaz: aşan çubukta "⚠" ve değer etiketinde "aşım", kartlarda simge.
// Grafik elle SVG: kütüphane yok (bağımlılık eklemeden, koyu temaya ve ölçeklemeye tam hâkimiyet; ADR-026 ile uyumlu).
import { useState } from 'react'
import { useNavigate } from 'react-router'
import { useAnalizKapasite, useAnalizYedeklilik, useUyarilar } from '../../api/sorgular.js'
import { binaListesi, cubukDuzeni, oranMetni } from '../../alan/analiz.js'
import { hataGosterimi } from '../../alan/hata_esleme.js'
import { sayaclariHazirla } from '../../alan/sayaclar.js'
import { useKampus } from '../../durum/kampus.js'
import { useSimulasyon } from '../../durum/Simulasyon.jsx'
import s from './Analiz.module.css'

const SIMGE = { iyi: '✓', uyari: '⚠', hata: '⚠', bilinmiyor: '–' }

function SonucKartlari({ ozet }) {
  return (
    <ul className={s.kartlar} aria-label="Sonuç kartları">
      {sayaclariHazirla(ozet).map((k) => (
        <li key={k.anahtar} className={`${s.kart} ${s[k.durum] ?? ''}`} data-testid="sonuc-karti"
          aria-label={`${k.etiket}: ${k.deger ?? 'bilinmiyor'}`}>
          <div className={s.kartUst}>
            <b className={s.kartSayi}>{k.deger ?? '–'}</b>
            <span className={s.simge} aria-hidden="true">{SIMGE[k.durum]}</span>
          </div>
          <span className={s.kartAd}>{k.etiket}</span>
          <span className={s.kartAciklama}>{k.aciklama}</span>
        </li>
      ))}
    </ul>
  )
}

function OranGrafigi({ kapasite, kampus }) {
  const navigate = useNavigate()
  const [odak, setOdak] = useState(null)
  const d = cubukDuzeni(kapasite.binalar, kapasite.esik)
  const git = (b) => navigate(`/${kampus}/harita?secili=${encodeURIComponent(b)}`)
  const esikEtiketi = `${kapasite.esik}:1 · tasarım varsayımı`
  return (
    <section className={s.bolum} aria-labelledby="oran-baslik">
      <h3 id="oran-baslik" className={s.bolumBaslik}>Aşırı abonelik (20:1), bina başına
        <span className={s.sayi}>{kapasite.asan_sayisi} aşım</span></h3>
      <p className={s.bilgi}>Oran = binadaki uç portların toplam hızı / bir bina hattı ({kapasite.hat_gbps} Gbps, aktif-pasif).
        Büyükten küçüğe. Çubuğa tıklayınca bina Harita'da seçili açılır.</p>
      <p className={s.odak} role="status" data-testid="grafik-odak">
        {odak
          ? <>{odak.ad} (<code>{odak.bina}</code>): <b>{oranMetni(odak.oran)}:1</b>{odak.asim ? ' · eşik aşıldı' : ' · eşiğin altında'}</>
          : 'Bir çubuğun üzerine gelin: bina adı ve oran burada görünür.'}
      </p>
      <div className={s.grafikKutusu}>
        <svg viewBox={`0 0 ${d.genislik} ${d.yukseklik}`} className={s.grafik} role="img" data-testid="oran-grafigi"
          aria-label={`20:1 oranı, ${kapasite.binalar.length} bina; ${kapasite.asan_sayisi} bina eşiği aşıyor`}>
          {d.tikler.map((t) => (
            <g key={t.deger} className={s.tik}>
              <line x1={t.x} x2={t.x} y1={28} y2={d.yukseklik - 22} />
              <text x={t.x} y={d.yukseklik - 6} textAnchor="middle">{t.deger}</text>
            </g>
          ))}
          {d.cubuklar.map((c) => (
            <g key={c.bina} className={`${s.cubukSatiri} ${c.asim ? s.asim : s.normal}`} data-testid="oran-cubugu"
              data-asim={c.asim} role="link" tabIndex={0}
              aria-label={`${c.ad} (${c.bina}): ${oranMetni(c.oran)}:1${c.asim ? ', eşik aşıldı' : ''}. Harita'da göster`}
              onMouseEnter={() => setOdak(c)} onMouseLeave={() => setOdak(null)} onFocus={() => setOdak(c)}
              onBlur={() => setOdak(null)} onClick={() => git(c.bina)}
              onKeyDown={(e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); git(c.bina) } }}>
              <title>{`${c.ad} (${c.bina}): ${oranMetni(c.oran)}:1`}</title>
              <rect className={s.satirZemin} x={0} y={c.y - 4} width={d.genislik} height={24} />
              <text className={s.binaKod} x={d.x(0) - 8} y={c.y + 12} textAnchor="end">{c.bina}</text>
              <rect className={s.cubuk} x={d.x(0)} y={c.y} width={Math.max(c.boy, 1)} height={16} rx={3} />
              <text className={s.deger} x={c.etiketX} y={c.y + 12}>{c.asim ? '⚠ ' : ''}{oranMetni(c.oran)}{c.asim ? ' aşım' : ''}</text>
            </g>
          ))}
          <g className={s.esik} data-testid="esik-cizgisi">
            <line x1={d.esikX} x2={d.esikX} y1={22} y2={d.yukseklik - 22} />
            <text x={d.esikX} y={16} textAnchor="middle">{esikEtiketi}</text>
          </g>
        </svg>
      </div>
      <p className={s.dipnot} title={kapasite.esik_dayanagi}>
        Eşik: {kapasite.esik_dayanagi}. Değerler sentetik.
        {kapasite.hesaplanamayan.map((h) => (
          <span key={h.bina} className={s.hesaplanamayan} data-testid="hesaplanamayan"> Hesaplanamayan: {h.bina} ({h.neden}).</span>
        ))}
      </p>
    </section>
  )
}

function N1Tablosu({ yedeklilik, kampus }) {
  const navigate = useNavigate()
  const sim = useSimulasyon()
  const ac = (kod) => {
    sim.senaryoUygula({ cihaz: [kod], hat: [] })
    navigate(`/${kampus}/mantiksal?secili=${encodeURIComponent(kod)}`)
  }
  return (
    <section className={s.bolum} aria-labelledby="n1-baslik">
      <h3 id="n1-baslik" className={s.bolumBaslik}>N-1: tek switch arızası <span className={s.sayi}>{yedeklilik.satirlar.length}</span></h3>
      <p className={s.bilgi}>Her dağıtım, sunucu ve çekirdek switch'i tek başına arızalı sayılır (hesap /senaryo ile aynı).
        Sıra: {yedeklilik.siralama}.</p>
      <div className={s.tabloKutusu}>
        <table className={s.tablo} data-testid="n1-tablosu">
          <thead>
            <tr><th>Arızalı switch</th><th>Kopan bina</th><th>Yedeğe geçen bina</th><th className={s.sayiSutun}>Erişilemeyen cihaz</th><th><span className={s.gizli}>Eylem</span></th></tr>
          </thead>
          <tbody>
            {yedeklilik.satirlar.map((r) => (
              <tr key={r.arizali} data-testid="n1-satiri" data-etkisiz={r.etkisiz} className={r.etkisiz ? s.etkisiz : undefined}>
                <td><code className={s.kod}>{r.arizali}</code> <span className={s.tur}>{r.tur_adi}</span>
                  {r.etkisiz && <span className={s.etkisizEtiket}>✓ etkisiz</span>}</td>
                <td>
                  <span className={r.kopan_binalar.length ? s.kotu : s.sessiz}>
                    <b>{r.kopan_binalar.length}</b> {binaListesi(r.kopan_binalar)}</span>
                  {r.kismi_binalar.length > 0 && <span className={s.kismi}>kısmi: {binaListesi(r.kismi_binalar)}</span>}
                </td>
                <td><span className={r.yedege_gecen_binalar.length ? s.yedek : s.sessiz}>
                  <b>{r.yedege_gecen_binalar.length}</b> {binaListesi(r.yedege_gecen_binalar)}</span></td>
                <td className={s.sayiSutun}><b className={r.erisilemeyen_cihaz ? s.kotu : s.sessiz}>{r.erisilemeyen_cihaz}</b></td>
                <td><button type="button" className={s.ikincil} onClick={() => ac(r.arizali)}
                  aria-label={`${r.arizali} arızasını simülasyonda aç`}>Simülasyonda aç</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

export default function Analiz() {
  const kampus = useKampus()
  const uyarilar = useUyarilar(kampus)
  const kapasite = useAnalizKapasite(kampus)
  const yedeklilik = useAnalizYedeklilik(kampus)

  const hata = kapasite.error ?? yedeklilik.error
  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={s.ekran}><div className={s.hataKutusu} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div></div>
  }
  return (
    <div className={s.ekran}>
      <div className={s.icerik}>
        <header className={s.baslik}>
          <h2>Analiz</h2>
          <p className={s.altBaslik}>Kapasite ve yedeklilik · kayıtlı (gerçek) tasarım · sentetik veri</p>
        </header>
        <SonucKartlari ozet={uyarilar.data?.ozet} />
        {kapasite.data ? <OranGrafigi kapasite={kapasite.data} kampus={kampus} /> : <p className={s.bilgi}>20:1 tablosu yükleniyor…</p>}
        {yedeklilik.data ? <N1Tablosu yedeklilik={yedeklilik.data} kampus={kampus} /> : <p className={s.bilgi}>N-1 tablosu yükleniyor…</p>}
      </div>
    </div>
  )
}

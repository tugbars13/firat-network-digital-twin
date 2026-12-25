// Harita (2B) ve 3B ekranlarının ortak düzeni: solda görünüm, sağda BinaPaneli.
// Veri buradan istenir (Query önbelleği sayesinde iki ekran arasında geçişte tekrar indirilmez);
// kampüse özgü bilgiler veriden türetilir (alan/kampus_turetme.js), görünümlere hazır verilir.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useBaglantilar, useBinalar, useBinaSekilleri, useBinaTurleri, useCihazlar, useEslesme, useKampusSiniri, useKampusZemini, useTumBaglantilar, useYazilabilir }
  from '../api/sorgular.js'
import { binaIciSema, cizgiler, hatDurumu, hatYolu, ortakKanallar, rogarlar } from '../alan/kablo_yolu.js'
import { enlemBoylamMetre, metreEnlemBoylam } from '../alan/geo.js'
import { kapsamdaMi } from '../alan/ag_kapsami.js'
import { uclar } from '../api/uclar.js'
import { hataGosterimi } from '../alan/hata_esleme.js'
import { binaBosMu, binaDegisenAlanlar, binaGovdesi, binaSilmeOnayi, sekilsizBinalar, tasimaGovdesi } from '../alan/harita_duzenleme.js'
import { useOnay } from '../durum/Onay.jsx'
import { useYazma } from '../durum/yazma.js'
import BinaFormu from '../bilesenler/BinaFormu.jsx'
import { ilerlemeMetni, siradaki } from '../alan/bina_eslesme.js'
import { seciliBinasi, seciliHat } from '../alan/secim.js'
import { binaPoligonlari, osmSekliVar, overtureAtfi, tabanAlani } from '../alan/harita_sekli.js'
import { simulasyonAktif } from '../alan/simulasyon.js'
import { binalarinMerkezi, kameraKumeleri, omurgaHatlari, omurgaRenkleri, veriMerkeziBinasi } from '../alan/kampus_turetme.js'
import { useKampus, useSecili } from '../durum/kampus.js'
import { useSimulasyon } from '../durum/Simulasyon.jsx'
import BinaPaneli from '../bilesenler/BinaPaneli.jsx'
import EslesmeOnayi from './Harita/EslesmeOnayi.jsx'
import Harita2B from './Harita/Harita2B.jsx'
import Sahne3B from './Sahne3B/Sahne3B.jsx'
import s from './GorunumDuzeni.module.css'

const BINA_ICI_YARICAP_M = 14      // bina içi şemasının yarıçapı (görsel tercih; gerçek yerleşim değil)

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
  // Bütün bağlantılar yalnız Harita'da bina seçilince (bina içi kablolar) istenir; önbellekteyse hemen kullanılır
  const qTumBaglantilar = useTumBaglantilar(kampus, { yalnizOnbellek: !seciliKod || gorunum === '3B' })
  const qSinir = useKampusSiniri(kampus)
  const qZemin = useKampusZemini(kampus, gorunum === '3B')
  // Şekiller 13 Aralık'tan beri Harita'da da çizilir (ADR-034): iki görünüm de şekilleri bekler. Sınır beklenmez ve
  // hatası görünümü durdurmaz (yalnız süs çizgisi; 404 zaten null)
  const sorgular = [qBinalar, qCihazlar, qBaglantilar, qSekiller]
  const hata = sorgular.find((q) => q.error)?.error
  const yukleniyor = sorgular.some((q) => q.isPending)

  const binalar = qBinalar.data ?? []
  const cihazlar = qCihazlar.data ?? []
  const baglantilar = qBaglantilar.data ?? []

  // --- bina ekle / taşı / sil (P5). Bütün yazmalar durum/yazma.js'ten; korunan kampüste ve simülasyonda kapalı ---
  const yaz = useYazma()
  const yazilabilir = useYazilabilir(kampus) && !simulasyonAktif(sim)
  const { data: turler = [] } = useBinaTurleri()
  const [ekleModu, setEkleModu] = useState(false)
  const { onayIste } = useOnay()
  const [binaForm, setBinaForm] = useState(null)       // ekleme: {yer, alanHatalari}; düzenleme: {bina, alanHatalari}
  const [tasima, setTasima] = useState(null)           // {kod, yer, oynadi}: yalnız ekranda; Kaydet'e kadar veri değişmez
  // Son sürüklenen konum ayrıca ref'te: Leaflet'in dragend'i React dışından gelir, durum bir sonraki çizimde güncellenir;
  // kullanıcı (ya da test) hemen Kaydet'e basarsa eski konum okunmasın (8 Aralık, e2e'de görülen yarış)
  const tasimaYeri = useRef(null)
  const vazgec = useCallback(() => { setEkleModu(false); setTasima(null) }, [])
  // Yazma kapanırsa (simülasyon başladı, kampüs değişti, veritabanı gitti) yarım kalan düzenleme bırakılır
  useEffect(() => { if (!yazilabilir) { vazgec(); setBinaForm(null) } }, [yazilabilir, vazgec])
  useEffect(() => { vazgec(); setBinaForm(null) }, [kampus, gorunum, vazgec])
  useEffect(() => {
    if (!ekleModu && !tasima) return undefined
    const tus = (e) => { if (e.key === 'Escape') vazgec() }
    window.addEventListener('keydown', tus)
    return () => window.removeEventListener('keydown', tus)
  }, [ekleModu, tasima, vazgec])

  const binaKaydet = async (f) => {
    if (binaForm.bina) return binaDuzenle(binaForm.bina, f)
    const govde = binaGovdesi(f, binaForm.yer)
    const y = await yaz({ form: 'bina-ekle', baslik: `${govde.kod ?? 'Bina'} eklendi`, istek: () => uclar.binaEkle(kampus, govde),
      alanHatasi: (alanlar) => setBinaForm((x) => x && { ...x, alanHatalari: alanlar }) })
    if (y) { setBinaForm(null); setSecili(y.kayit.kod) }
  }
  const tasimaKaydet = async () => {
    const bina = binalar.find((b) => b.kod === tasima.kod)
    const govde = bina && tasimaGovdesi(bina, tasimaYeri.current)
    if (!govde) { setTasima(null); return }           // yerinden oynamadı: istek yok
    const y = await yaz({ baslik: `${tasima.kod} taşındı`, istek: () => uclar.binaGuncelle(kampus, tasima.kod, govde) })
    if (y) setTasima(null)
  }
  // Düzenleme: yalnız değişen alanlar PATCH'e (kod hiç gitmez); hiçbir şey değişmediyse istek yok
  const binaDuzenle = async (bina, f) => {
    const govde = binaDegisenAlanlar(bina, f)
    if (!Object.keys(govde).length) { setBinaForm(null); return }
    const y = await yaz({ form: 'bina-duzenle', baslik: `${bina.kod} güncellendi`, istek: () => uclar.binaGuncelle(kampus, bina.kod, govde),
      alanHatasi: (alanlar) => setBinaForm((x) => x && { ...x, alanHatalari: alanlar }) })
    if (y) setBinaForm(null)
  }
  // Silme: boş binada önce kısa onay (8 Aralık kararı); içi doluysa backend'in 409 listesi onay penceresini açar
  const binaSil = async (kod) => {
    if (binaBosMu(cihazlar, kod) && !(await onayIste(binaSilmeOnayi(kod)))) return
    const y = await yaz({ baslik: `${kod} silindi`, istek: () => uclar.binaSil(kampus, kod),
      zincirIstek: () => uclar.binaSil(kampus, kod, true) })
    if (y) setSecili(null)
  }
  const duzen = {
    yazilabilir, ekleModu, tasima, vazgec, tasimaKaydet,
    ekleBasla: () => { setTasima(null); setEkleModu(true) },
    noktaSecildi: (yer) => { setEkleModu(false); setBinaForm({ yer, alanHatalari: {} }) },
    tasimaSurukle: (yer) => { tasimaYeri.current = yer; setTasima((t) => t && { ...t, yer, oynadi: true }) },
  }
  const tasimaBasla = (kod) => {
    const b = binalar.find((x) => x.kod === kod)
    if (!b) return
    tasimaYeri.current = { enlem: b.enlem, boylam: b.boylam }
    setEkleModu(false)
    setTasima({ kod, yer: tasimaYeri.current, oynadi: false })
  }


  // --- eşleşme onayı (ADR-038): sorulan bina hep listedeki ilk "bekliyor"dur; ayrıca sıra tutulmaz ---
  const { data: eslesme } = useEslesme(kampus, gorunum !== '3B' && yazilabilir)
  const [onayAcik, setOnayAcik] = useState(false)
  const [reddedilen, setReddedilen] = useState(null)      // "Hayır" denen ağ binası: haritaya tıklama bekleniyor
  const [sonKarar, setSonKarar] = useState(null)
  // Kaydı süren ağ binası: aynı soruya ikinci Enter/tık yok sayılır. Kilit binaya özeldir: kart sonraki soruya, bütün
  // sorgular yenilenmeden geçer; genel kilit o arada verilen yeni cevabı yutardı.
  const kaydedilen = useRef(null)
  useEffect(() => { setOnayAcik(false); setReddedilen(null); setSonKarar(null) }, [kampus, gorunum])
  const onayGorunur = onayAcik && yazilabilir && !!eslesme?.uygun
  const soru = onayGorunur ? siradaki(eslesme.binalar) : null
  const aday = soru && reddedilen !== soru.kod ? soru.aday : null
  const kararVer = async (kod, karar, bina) => {
    if (kaydedilen.current === kod) return
    kaydedilen.current = kod
    try {
      const basliklar = { evet: `${kod} eşleşti`, haritada_yok: `${kod}: haritada yok`, emin_degil: `${kod}: emin değilim`, geri_al: `${kod} geri alındı` }
      const y = await yaz({ form: 'eslesme', sessiz: true, baslik: basliklar[karar], istek: () => uclar.eslesmeKarari(kampus, { kod, karar, ...(bina ? { bina } : {}) }) })
      if (y) {
        setReddedilen((r) => (r === kod ? null : r))      // sonraki soruya bu arada denen "Hayır" kalsın
        setSonKarar(karar === 'geri_al' ? null : kod)
      }
    } finally { if (kaydedilen.current === kod) kaydedilen.current = null }
  }

  const sekiller = useMemo(() => binaPoligonlari(qSekiller.data), [qSekiller.data])      // kod → Leaflet çokgeni (şekilsiz bina listede yok)
  const binaAlanlari = useMemo(() => Object.fromEntries(Object.entries(sekiller).map(([kod, p]) => [kod, tabanAlani(p)])), [sekiller])
  const turetilmis = useMemo(() => ({
    veriMerkezi: veriMerkeziBinasi(binalar),
    omurgaRenk: omurgaRenkleri(binalar, cihazlar),
    kameraKumeleri: kameraKumeleri(binalar),
    merkez: binalarinMerkezi(binalar),
    hatlar: omurgaHatlari(binalar, cihazlar, baglantilar),
    binaYeri: Object.fromEntries(binalar.map((b) => [b.kod, [b.enlem, b.boylam]])),
    // şekil listesi yoksa (kampüste hiç şekil yok: 404 → null) bütün binalar şekilsizdir
    sekilsiz: qSekiller.isSuccess ? sekilsizBinalar(binalar, qSekiller.data) : new Set(),
    osmAtif: osmSekliVar(qSekiller.data),
    overtureAtif: overtureAtfi(qSekiller.data),     // ADR-035: Overture şekilleri varsa atıf (2B ve 3B)
    sekilKaynagi: Object.fromEntries((qSekiller.data?.features ?? []).map((f) => [f.properties.kod, f.properties.kaynak])),
  }), [binalar, cihazlar, baglantilar, qSekiller.isSuccess, qSekiller.data])

  // Seçim üç görünümde ortaktır. Mantıksal'da bir cihaz ya da kablo seçiliyse Harita ve 3B onun binasını gösterir.
  // 14 Aralık: 3B'de seçili kod 3B'nin çizdiği bina-arası hatlardan biriyse seçim HATTIR (tıklayınca kopmaz, seçilir;
  // panel bilgisini ve "Arıza simüle et"i gösterir); o zaman bina vurgulanmaz. Harita'da hat tıklaması eskisi gibi.
  const hat3B = gorunum === '3B' ? seciliHat(seciliKod, turetilmis.hatlar) : null
  const secili = useMemo(() => (hat3B ? null : seciliBinasi(seciliKod, binalar, cihazlar, qTumBaglantilar.data)),
    [hat3B, seciliKod, binalar, cihazlar, qTumBaglantilar.data])

  // --- kablolar (ADR-041): yol ve durum bir kez hesaplanır; 2B yolu, 3B kemeri aynı durumla çizer. Yerel metre; orijin 3B ile aynı.
  const orijin = useMemo(() => binalar.find((b) => b.kod === turetilmis.veriMerkezi) ?? binalar[0] ?? null, [binalar, turetilmis.veriMerkezi])
  const yollar = useMemo(() => (orijin ? turetilmis.hatlar : [])
    .map((hat) => ({ hat, yol: hatYolu(hat, turetilmis.binaYeri, ([boylam, enlem]) => enlemBoylamMetre(enlem, boylam, orijin)) }))
    .filter((h) => h.yol), [turetilmis, orijin])
  const kablo = useMemo(() => {
    const d = { kopan: sim.kopan, arizali: sim.arizali, kopanCihazlar: sim.sonuc?.kopan_cihazlar, yedekHatlar: sim.sonuc?.devreye_giren_yedekler,
      simAktif: simulasyonAktif(sim), secili: kapsamdaMi(binalar.find((b) => b.kod === secili)) ? secili : null, seciliHat: hat3B?.kod ?? null }
    const hatlar = yollar.map((h) => ({ ...h, durum: hatDurumu(h.hat, d) }))
    return { hatlar, cizgiler: cizgiler(hatlar), rogarlar: rogarlar(yollar.map((h) => h.yol)) }
  }, [yollar, sim, binalar, secili, hat3B])
  const binaIci = useMemo(() => {
    const b = binalar.find((x) => x.kod === secili)
    if (!b || !orijin || !qTumBaglantilar.data) return null
    const sema = binaIciSema(secili, cihazlar, qTumBaglantilar.data, enlemBoylamMetre(b.enlem, b.boylam, orijin), BINA_ICI_YARICAP_M)
    return sema.dugumler.length ? sema : null
  }, [secili, binalar, cihazlar, qTumBaglantilar.data, orijin])
  // 3B "Fiziksel güzergahı göster" (ADR-042): seçili binanın hatları zeminde; düğme başka bina seçilince de açık kalır
  const [fizikselAcik, setFizikselAcik] = useState(false)
  useEffect(() => { setFizikselAcik(false) }, [kampus])
  const binaHatlari = useMemo(() => (secili ? kablo.hatlar.filter(({ hat }) => hat.a === secili || hat.b === secili) : []), [kablo, secili])
  const guzergahVar = binaHatlari.some(({ hat }) => hat.guzergah)
  const fiziksel = useMemo(() => {
    if (!fizikselAcik || !guzergahVar) return null
    const cizilen = binaHatlari.filter(({ hat }) => hat.guzergah)
    return { bina: secili, cizgiler: cizgiler(cizilen), ortaklar: ortakKanallar(cizilen) }
  }, [fizikselAcik, guzergahVar, binaHatlari, secili])
  const latLng = useCallback((p) => metreEnlemBoylam(p, orijin), [orijin])

  // Senaryo hesabının hatası (ör. bilinmeyen cihaz kodu: 400) artık simülasyon şeridinde bildirilir (her sekmede, bir kez)

  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={s.hata} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div>
  }
  if (yukleniyor) return <div className={s.yukleniyor}>Veriler yükleniyor…</div>

  const ortak = {
    binalar, hatlar: turetilmis.hatlar, kopan: sim.kopan, secili, setSecili,
    toggleKopan: sim.hatDegistir, durum: sim.binaDurumu, veriMerkezi: turetilmis.veriMerkezi,
    // P4: simülasyonda etkilenmeyen binalar sönük (yanıttan, hesap yok); hatların durumu kablo içinde
    simAktif: simulasyonAktif(sim), kablo, binaAlanlari,
  }
  return (
    <div className={s.duzen}>
      <div className={s.gorunum}>
        {gorunum === '3B'
          ? <Sahne3B {...ortak} binaSekilleri={qSekiller.data} omurgaRenk={turetilmis.omurgaRenk}
              overtureAtif={turetilmis.overtureAtif} fiziksel={fiziksel}
              kameraKumeleri={turetilmis.kameraKumeleri} sinir={qSinir.data ?? null} zemin={qZemin.data ?? null} />
          : <Harita2B key={kampus} {...ortak} binaIci={binaIci} latLng={latLng} merkez={turetilmis.merkez}
              sekilsiz={turetilmis.sekilsiz} sekiller={sekiller} osmAtif={turetilmis.osmAtif}
              overtureAtif={turetilmis.overtureAtif} sinir={qSinir.data ?? null} duzen={duzen}
              eslesme={soru && { adayKod: aday?.kod ?? null, enlem: soru.enlem, boylam: soru.boylam,
                // "Bu bina mı?" sorusu açıkken tıklama yok sayılır: önce Hayır denir, sonra doğru bina seçilir
                binaTiklandi: (kod) => { if (!aday) kararVer(soru.kod, 'evet', kod) } }}
              onayDugmesi={eslesme?.uygun && yazilabilir && !onayAcik && (
                <button onClick={() => { vazgec(); setSecili(null); setOnayAcik(true) }}>Bina adlarını onayla ({ilerlemeMetni(eslesme)})</button>
              )}
              onayKarti={onayGorunur && (
                <EslesmeOnayi durum={eslesme} soru={soru} aday={aday} sonKarar={sonKarar} onKarar={kararVer}
                  onHayir={() => setReddedilen(soru.kod)} onKapat={() => { setOnayAcik(false); setReddedilen(null) }} />
              )} />}
        <button className={s.panelDugme} onClick={() => setPanelAcik((a) => !a)} aria-expanded={panelAcik}
          aria-label={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'} title={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'}>
          {panelAcik ? '›' : '‹'}
        </button>
      </div>
      {panelAcik && <BinaPaneli binalar={binalar} cihazlar={cihazlar} gorunum={gorunum} secili={secili} seciliHat={hat3B}
        sekilKaynagi={turetilmis.sekilKaynagi}
        fiziksel={gorunum === '3B' && binaHatlari.length > 0 ? { acik: fizikselAcik && guzergahVar, varMi: guzergahVar, degistir: () => setFizikselAcik((a) => !a) } : null}
        yazilabilir={yazilabilir} tasiniyor={tasima?.kod ?? null} onTasi={tasimaBasla} onSil={binaSil}
        onDuzenle={(kod) => { const b = binalar.find((x) => x.kod === kod); if (b) setBinaForm({ bina: b, alanHatalari: {} }) }} />}
      {binaForm && (
        <BinaFormu yer={binaForm.yer} bina={binaForm.bina} turler={turler} alanHatalari={binaForm.alanHatalari}
          onKaydet={binaKaydet} onVazgec={() => setBinaForm(null)} />
      )}
    </div>
  )
}

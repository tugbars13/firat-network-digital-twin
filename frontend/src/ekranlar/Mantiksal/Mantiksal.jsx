// Mantıksal topoloji ekranı (H3 P2, okuma; ADR-027). Packet Tracer benzeri görünüm: cihazlar ve kablolar.
//
// Akış: veriler (bina, cihaz, BÜTÜN bağlantılar, uyarılar) → alan/yerlesim.js (saf: düğüm ve kenar listesi) →
// React Flow çizer. Ekranın tuttuğu tek durum hangi binaların ve hangi AP sayaçlarının açık olduğudur;
// seçili öğe adreste (?secili=KOD), Harita ve 3B ile ortaktır.
// Performans (K7): gruplar varsayılan kapalı (ilk açılışta 25 düğüm), düğümler memo, yalnız ekrandakiler çizilir.
// Yazma (P3): paletten sürükle-bırak → backend önerisi → form → POST cihazlar; cihazın kenarından sürükleyerek kablo →
// adaylar ucu (ADR-028) bağlanamayanları soluklaştırır → POST baglantilar. Ekran kural hesaplamaz: neyin olacağını
// adaylar ucu, sonucu yazma yanıtı söyler; kablo çekilemeyince nedeni ("Boş port yok (1/1 dolu)") üstteki şeritte
// ve bildirimde yazar, metin de adaylar ucunun yanıtından gelir (kaynak_dolu, kaynak_port, elenen); bütün yazmalar durum/yazma.js'ten geçer (geçersiz kılma, bildirim, 409 onayı).
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Background, ConnectionMode, Controls, MiniMap, Panel, ReactFlow, ReactFlowProvider, useReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { useQueryClient } from '@tanstack/react-query'
import { kampusAnahtari, useBinalar, useCihazlar, useKatalogCihazlar, useTumBaglantilar, useUyarilar, useYazilabilir } from '../../api/sorgular.js'
import { uclar } from '../../api/uclar.js'
import { hataGosterimi } from '../../alan/hata_esleme.js'
import { mantiksalGorunum } from '../../alan/yerlesim.js'
import { adayGorunumu, birakilanBina, elenmeMetni, kaynakDoluMetni } from '../../alan/yazma.js'
import { seciliBinasi } from '../../alan/secim.js'
import { simKenarStili, simulasyonAktif, simulasyonGorunumu } from '../../alan/simulasyon.js'
import { useSimulasyon } from '../../durum/Simulasyon.jsx'
import { useBildirim } from '../../durum/Bildirimler.jsx'
import { useYazma } from '../../durum/yazma.js'
import CihazFormu from '../../bilesenler/CihazFormu.jsx'
import Palet, { SURUKLEME_TURU } from './Palet.jsx'
import { useKampus, useSecili } from '../../durum/kampus.js'
import { KABLO_RENK } from '../../tasarim/renkler.js'
import { DUGUM_TURLERI, MantiksalEylem } from './dugumler.jsx'
import SeciliPaneli from './SeciliPaneli.jsx'
import d from '../GorunumDuzeni.module.css'
import s from './Mantiksal.module.css'

// Sığdırma payı: üstteki araç çubuğu ve alttaki lejant çekirdek/son binaların üstünü örtmesin
const SIGDIR = { padding: { top: '110px', bottom: '40px', left: '40px', right: '60px' } }

const kenarStili = (stil, seciliMi) => ({
  stroke: stil.spof ? KABLO_RENK.spof : KABLO_RENK[stil.cins],
  strokeWidth: stil.kalinlik + (seciliMi ? 2 : 0),
  strokeDasharray: stil.kesikli ? '7 5' : undefined,
  opacity: seciliMi ? 1 : 0.85,
})

function Lejant() {
  const cizgi = (renk, kalinlik, kesikli) => (
    <svg width="34" height="10" aria-hidden="true">
      <line x1="2" y1="5" x2="32" y2="5" stroke={renk} strokeWidth={kalinlik} strokeDasharray={kesikli ? '7 5' : undefined} />
    </svg>
  )
  // Katlanabilir: dar ekranda (< 1366 px) kapalı açılır, sol alttaki binaları örtmesin
  const genis = typeof window === 'undefined' || window.innerWidth >= 1366
  return (
    <details className={s.lejantKutu} open={genis}>
      <summary>Lejant</summary>
      <div className={s.lejant}>
      {cizgi(KABLO_RENK['tek-modlu'], 2.5)}<span>Tek modlu fiber (binalar arası)</span>
      {cizgi(KABLO_RENK['cok-modlu'], 2.5)}<span>Çok modlu fiber (bina içi)</span>
      {cizgi(KABLO_RENK.bakir, 1.25)}<span>Bakır (AP)</span>
      {cizgi('#8B9BB8', 2.5, true)}<span>Yedek hat (kesikli)</span>
      {cizgi('#8B9BB8', 4)}<span>Kalınlık = hız (1G · 10G · 40G)</span>
      {cizgi(KABLO_RENK.spof, 2.5)}<span>Tek hata noktası (SPOF) kablo</span>
      <span className={s.halka} /><span>SPOF cihaz (kırmızı halka)</span>
      </div>
    </details>
  )
}

function Tuval({ binalar, cihazlar, baglantilar, uyarilar, katalog, yazilabilir }) {
  const [secili, setSecili] = useSecili()
  const sim = useSimulasyon()
  const kampus = useKampus()
  const rf = useReactFlow()
  const yaz = useYazma()
  const { bildir } = useBildirim()
  const [form, setForm] = useState(null)            // {bina, tur, baslangic, alanHatalari}
  const [aday, setAday] = useState(null)            // kablo çekerken: {kaynak, adaylar: Set}
  const adayRef = useRef(null)
  // kablo neden çekilemiyor? {metin, kaynak: 'uc' (uca gelindi) | 'dolu' (sürüklemede) | 'hedef' (soluk cihaz), kod}
  const [neden, setNeden] = useState(null)
  const uzerindeki = useRef(null)                   // fare hangi cihazın ucunda (yarış: cevap gelmeden ayrıldıysa yazma)
  const qc = useQueryClient()
  const gosterilecek = useRef(null)                 // yeni eklenen cihaz: çizilince görünüm üzerine kayar
  const [acikGruplar, setAcikGruplar] = useState(() => new Set())
  const [acikAp, setAcikAp] = useState(() => new Set())
  const odak = useRef(secili ?? null)                 // açılışta adresteki öğeye odaklan

  const { spof, asim } = useMemo(() => ({
    spof: new Set(uyarilar.filter((u) => u.kural === 'SPOF').map((u) => u.oge)),
    asim: new Set(uyarilar.filter((u) => u.kural === '20:1-asimi').map((u) => u.oge)),
  }), [uyarilar])
  const cihazBina = useMemo(() => Object.fromEntries(cihazlar.map((c) => [c.kod, c.bina])), [cihazlar])

  const gorunum = useMemo(() => mantiksalGorunum(binalar, cihazlar, baglantilar, { acikGruplar, acikAp, spof, asim }),
    [binalar, cihazlar, baglantilar, acikGruplar, acikAp, spof, asim])

  // Seçili cihaz kapalı bir grubun (ya da kapalı AP sayacının) içindeyse orayı aç: "Göster" bağlantıları (P6) da böyle çalışır.
  // Yalnız SEÇİM değişince çalışır (açılacak yer adım adım: önce grup, sonra AP sayacı). Kullanıcı grubu kapatınca
  // çalışmaz; yoksa adres güncellemesi bir adım geç geldiği için grup hemen yeniden açılıyordu (P2 testinde bulundu).
  const acilanSecim = useRef(null)
  useEffect(() => {
    if (acilanSecim.current?.kod !== secili) acilanSecim.current = { kod: secili, bitti: false }
    const durum = acilanSecim.current
    if (!secili || durum.bitti) return
    const t = gorunum.temsil[secili]
    if (!t || t === secili) { durum.bitti = true; return }      // cihaz zaten görünüyor (ya da cihaz değil)
    if (t.startsWith('grup:')) setAcikGruplar((g) => new Set(g).add(t.slice(5)))
    else if (t.startsWith('ap:')) setAcikAp((a) => new Set(a).add(t.slice(3)))
    odak.current = secili
  }, [secili, gorunum.temsil])

  // Odak: düğüm ekranda oluştuktan sonra kamerayı ona götür
  useEffect(() => {
    const hedef = odak.current
    if (!hedef || !gorunum.nodes.some((n) => n.id === hedef || n.id === `grup:${hedef}`)) return
    const id = gorunum.nodes.some((n) => n.id === hedef) ? hedef : `grup:${hedef}`
    odak.current = null
    requestAnimationFrame(() => rf.fitView({ nodes: [{ id }], maxZoom: 1.1, duration: 350 }))
  }, [gorunum.nodes, rf])

  const grupDegistir = useCallback((bina) => {
    setAcikGruplar((g) => {
      const yeni = new Set(g)
      if (yeni.has(bina)) {
        yeni.delete(bina)
        // içindeki seçili cihaz kapanınca seçim binaya geçer (yoksa yukarıdaki etki grubu hemen yeniden açardı)
        if (secili && cihazBina[secili] === bina) setSecili(bina)
      } else {
        yeni.add(bina)
        odak.current = bina
      }
      return yeni
    })
  }, [secili, cihazBina, setSecili])
  const apDegistir = useCallback((anahtar) => {
    setAcikAp((a) => { const yeni = new Set(a); yeni.has(anahtar) ? yeni.delete(anahtar) : yeni.add(anahtar); return yeni })
  }, [])
  // adaylar yanıtı önbellekte (kampüs anahtarı altında): uca gelince ve sürüklemede aynı cevap; yazınca geçersiz olur
  const adaylariGetir = useCallback((kod) => qc.fetchQuery({
    queryKey: [...kampusAnahtari(kampus), 'adaylar', kod], queryFn: () => uclar.baglantiAdaylari(kampus, kod),
  }), [qc, kampus])
  // bağlantı ucunun üzerine gelince: kaynak doluysa neden hemen görünür (sürüklemeden önce)
  const ucUzerinde = useCallback(async (kod) => {
    uzerindeki.current = kod
    if (adayRef.current) return
    try {
      const metin = kaynakDoluMetni(await adaylariGetir(kod))
      if (metin && uzerindeki.current === kod && !adayRef.current) setNeden({ metin: `${kod}: ${metin}`, kaynak: 'uc', kod })
    } catch { /* uç cevap vermezse ipucu yok; sürüklemede yine denenir */ }
  }, [adaylariGetir])
  const ucAyrildi = useCallback((kod) => {
    if (uzerindeki.current === kod) uzerindeki.current = null
    setNeden((n) => (n?.kaynak === 'uc' && n.kod === kod ? null : n))
  }, [])
  const eylem = useMemo(() => ({ grupDegistir, apDegistir, yazilabilir, ucUzerinde, ucAyrildi }),
    [grupDegistir, apDegistir, yazilabilir, ucUzerinde, ucAyrildi])
  // sürüklemede çıkan "dolu" nedeni sürükleme bitse de birkaç saniye kalır (kullanıcı okuyabilsin)
  useEffect(() => {
    if (neden?.kaynak !== 'dolu') return undefined
    const z = setTimeout(() => setNeden((n) => (n === neden ? null : n)), 6000)
    return () => clearTimeout(z)
  }, [neden])

  // --- cihaz ekleme (P3): palet → bina → backend önerisi → form → POST ---
  const cihazEkleBaslat = useCallback(async (bina, { tur, model }) => {
    try {
      const o = await uclar.cihazOneri(kampus, bina, tur)
      setForm({ bina, tur, baslangic: { kod: o.kod, ad: o.ad, yonetim_ip: o.yonetim_ip ?? '', model: model ?? o.model, kat: '' },
        alanHatalari: {} })
    } catch (h) {
      await yaz({ baslik: 'Öneri alınamadı', istek: () => Promise.reject(h) })
    }
  }, [kampus, yaz])
  const cihazKaydet = useCallback(async (f) => {
    const govde = { bina: form.bina, tur: form.tur, kod: f.kod, ad: f.ad, model: f.model,
      yonetim_ip: f.yonetim_ip.trim() === '' ? null : f.yonetim_ip.trim(), ...(f.kat !== '' ? { kat: Number(f.kat) } : {}) }
    const y = await yaz({ form: 'cihaz-ekle', baslik: `${f.kod} eklendi`, istek: () => uclar.cihazEkle(kampus, govde),
      alanHatasi: (alanlar) => setForm((x) => x && { ...x, alanHatalari: alanlar }) })
    if (y) { setForm(null); gosterilecek.current = y.kayit.kod; setSecili(y.kayit.kod) }
  }, [form, kampus, yaz, setSecili])
  // Eklenen cihaz grubun en altına düşer ve ekran dışında kalabilir: düğüm çizilince yakınlaştırmayı değiştirmeden
  // görünümü onun üzerine kaydır (kullanıcı eklediğini hemen görsün, oradan kablo çekebilsin)
  useEffect(() => {
    const kod = gosterilecek.current
    if (!kod || !gorunum.nodes.some((n) => n.id === kod)) return
    gosterilecek.current = null
    const z = rf.getZoom()
    requestAnimationFrame(() => rf.fitView({ nodes: [{ id: kod }], minZoom: z, maxZoom: z, duration: 250 }))
  }, [gorunum.nodes, rf])
  const birak = useCallback((e) => {
    e.preventDefault()
    const veri = e.dataTransfer.getData(SURUKLEME_TURU)
    if (!veri) return
    const bina = birakilanBina(rf.screenToFlowPosition({ x: e.clientX, y: e.clientY }), gorunum.nodes)
    if (!bina) { bildir({ seviye: 'uyari', baslik: 'Bina seçilmedi', mesaj: ' Cihazı bir binanın kutusunun üzerine bırakın.' }); return }
    cihazEkleBaslat(bina, JSON.parse(veri))
  }, [rf, gorunum.nodes, bildir, cihazEkleBaslat])
  const seciliBina = useMemo(() => seciliBinasi(secili, binalar, cihazlar, baglantilar), [secili, binalar, cihazlar, baglantilar])
  const paletten = useCallback((m) => {
    if (!seciliBina) { bildir({ seviye: 'uyari', baslik: 'Önce bir bina seçin', mesaj: ' ya da modeli binanın üzerine sürükleyin.' }); return }
    cihazEkleBaslat(seciliBina, m)
  }, [seciliBina, bildir, cihazEkleBaslat])

  // --- kablo çekme (P3): hangi cihazlara bağlanabileceğini backend söyler (adaylar ucu, ADR-028) ---
  const kabloBasla = useCallback(async (_, { nodeId }) => {
    if (!nodeId || gorunum.temsil[nodeId] !== nodeId) return          // yalnız görünen cihazdan
    adayRef.current = { kaynak: nodeId, adaylar: new Set(), yukleniyor: true }
    try {
      const a = await adaylariGetir(nodeId)
      const dolu = kaynakDoluMetni(a)
      // sürükleme cevaptan önce bitmiş olsa da neden gösterilir: kısa bir sürüklemede de kullanıcı nedenini görmeli
      if (dolu) {
        setNeden({ metin: `${nodeId}: ${dolu}`, kaynak: 'dolu', kod: nodeId })
        bildir({ seviye: 'uyari', baslik: `${nodeId}: ${dolu}`,
          mesaj: ' Bu cihazdan yeni kablo çekilemez; önce kablolarından birini silin ya da başka bir cihaz seçin.' })
      }
      if (adayRef.current?.kaynak !== nodeId) return                   // sürükleme bitmiş
      adayRef.current = { kaynak: nodeId, adaylar: new Set(a.adaylar.map((x) => x.kod)), yanit: a, dolu: !!dolu }
      setAday(adayRef.current)
    } catch { adayRef.current = null }
  }, [gorunum.temsil, bildir, adaylariGetir])
  const kabloBitti = useCallback(() => {
    adayRef.current = null; setAday(null)
    setNeden((n) => (n?.kaynak === 'dolu' ? n : null))
  }, [])
  // kablo çekerken soluk bir cihazın üzerine gelince: neden bağlanamaz (adaylar yanıtının elenen listesinden)
  const cihazaGelindi = useCallback((_, n) => {
    const a = adayRef.current
    if (!a?.yanit || a.dolu || n.type !== 'cihaz' || n.id === a.kaynak || a.adaylar.has(n.id)) return
    const metin = elenmeMetni(a.yanit, n.id)
    if (metin) setNeden({ metin, kaynak: 'hedef', kod: n.id })
  }, [])
  const cihazdanCikildi = useCallback((_, n) => setNeden((x) => (x?.kaynak === 'hedef' && x.kod === n.id ? null : x)), [])
  const gecerliMi = useCallback((c) => {
    const a = adayRef.current
    if (!a) return false
    const diger = c.source === a.kaynak ? c.target : c.source
    return a.adaylar.has(diger)
  }, [])
  const kabloBagla = useCallback(async (c) => {
    const a = adayRef.current
    const kaynak = a?.kaynak ?? c.source
    const diger = c.source === kaynak ? c.target : c.source
    const y = await yaz({ baslik: `Kablo eklendi: ${kaynak} ↔ ${diger}`, istek: () => uclar.baglantiEkle(kampus, { uclar: [kaynak, diger] }) })
    if (y) setSecili(y.kayit.kod)
  }, [kampus, yaz, setSecili])
  const adayDurumu = useMemo(() => {
    if (!aday) return null
    const g = adayGorunumu(aday.adaylar, gorunum.temsil, aday.kaynak)
    // açık bir grubun içinde aday varsa grubun kendisi de soluk görünmesin
    gorunum.nodes.forEach((n) => { if (n.parentId && g.acik.has(n.id)) g.acik.add(n.parentId) })
    return g
  }, [aday, gorunum])

  const hepsiniAc = (apDahil) => {
    setAcikGruplar(new Set(binalar.map((b) => b.kod).concat(cihazlar.map((c) => c.bina))))
    if (apDahil) setAcikAp(new Set(cihazlar.filter((c) => c.tur !== 'AP').map((c) => c.kod).concat(binalar.map((b) => `${b.kod}:sahipsiz`))))
    requestAnimationFrame(() => rf.fitView({ ...SIGDIR, duration: 350 }))
  }
  const hepsiniKapat = () => {
    setAcikGruplar(new Set()); setAcikAp(new Set())
    if (secili && cihazBina[secili]) setSecili(cihazBina[secili])
    requestAnimationFrame(() => rf.fitView({ ...SIGDIR, duration: 350 }))
  }

  // Arıza simülasyonu (P4): ortak durum (durum/Simulasyon.jsx) + /senaryo yanıtı → düğüm/kenar sınıfları (saf eşleme)
  const simGorunum = useMemo(() => simulasyonGorunumu({ arizali: sim.arizali, kopan: sim.kopan }, sim.sonuc,
    gorunum.nodes, gorunum.edges, gorunum.temsil), [sim.arizali, sim.kopan, sim.sonuc, gorunum])

  const nodes = useMemo(() => gorunum.nodes.map((n) => {
    const simSinif = simGorunum?.dugum.get(n.id) ?? ''
    const sinif = adayDurumu
      ? (aday.dolu && n.id === aday.kaynak ? 'kaynakDolu' : adayDurumu.dogrudan.has(n.id) ? 'aday' : adayDurumu.acik.has(n.id) ? '' : 'soluk')
      : simSinif
    const secMi = n.id === secili || n.id === `grup:${secili}`
    return secMi || sinif ? { ...n, selected: secMi, className: sinif } : n
  }), [gorunum.nodes, secili, adayDurumu, aday, simGorunum])
  const edges = useMemo(() => gorunum.edges.map((e) => {
    const seciliMi = !!secili && e.data.kodlar.includes(secili)
    const temel = kenarStili(e.data.stil, seciliMi)
    return {
      ...e, selected: seciliMi, style: simGorunum ? simKenarStili(temel, simGorunum.kenar.get(e.id)) : temel, interactionWidth: 14,
      ...(e.data.sayi > 1 && !e.target.startsWith('ap:')
        ? { label: `×${e.data.sayi}`, labelStyle: { fill: '#E6EDF7', fontSize: 11 }, labelBgStyle: { fill: '#111A2E' } } : {}),
    }
  }), [gorunum.edges, secili, simGorunum])

  const o = gorunum.ozet
  return (
    <MantiksalEylem.Provider value={eylem}>
      <ReactFlow
        className={s.tuval} nodes={nodes} edges={edges} nodeTypes={DUGUM_TURLERI} colorMode="dark"
        fitView fitViewOptions={SIGDIR} minZoom={0.05} maxZoom={2} onlyRenderVisibleElements
        nodesDraggable={false} nodesConnectable={yazilabilir} elementsSelectable
        connectionMode={ConnectionMode.Loose} connectionRadius={36}
        onConnectStart={kabloBasla} onConnectEnd={kabloBitti} onConnect={kabloBagla} isValidConnection={gecerliMi}
        onNodeMouseEnter={cihazaGelindi} onNodeMouseLeave={cihazdanCikildi}
        onDragOver={(e) => { if (yazilabilir && e.dataTransfer.types.includes(SURUKLEME_TURU)) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy' } }}
        onDrop={birak}
        onNodeClick={(_, n) => setSecili(n.type === 'grup' ? n.data.bina : n.type === 'cihaz' ? n.id : secili)}
        onEdgeClick={(_, e) => setSecili(e.data.kodlar[0])}
        onPaneClick={() => setSecili(null)}
      >
        <Background color="#1E2A44" gap={28} />
        <Controls showInteractive={false} position="top-right" />
        <MiniMap pannable zoomable position="bottom-right" style={{ width: 160, height: 110 }} bgColor="#0E1628" maskColor="rgba(11, 18, 32, 0.7)"
          nodeColor={(n) => (n.data?.spof || n.data?.spofSayisi ? '#F87171' : n.type === 'grup' ? '#1E2A44' : '#38BDF8')} />
        <Panel position="top-left">
          <div className={s.arac}>
            <button onClick={() => hepsiniAc(false)}>Binaları aç</button>
            <button onClick={() => hepsiniAc(true)}>Hepsini aç (AP dahil)</button>
            <button onClick={hepsiniKapat}>Hepsini kapat</button>
            <span className={s.sayim} role="status" data-testid="mantiksal-sayim">
              <b>{o.gorunenCihaz}</b> / {o.toplamCihaz} cihaz · <b>{o.gorunenBaglanti}</b> / {o.toplamBaglanti} bağlantı ayrı ayrı gösteriliyor
            </span>
          </div>
        </Panel>
        {neden && (
          <Panel position="top-center">
            <div className={s.neden} role="status" data-testid="kablo-nedeni">⚠ {neden.metin}</div>
          </Panel>
        )}
        <Panel position="center-left">
          <Palet katalog={katalog} yazilabilir={yazilabilir} seciliBina={seciliBina} onSec={paletten} />
        </Panel>
        <Panel position="bottom-left"><Lejant /></Panel>
      </ReactFlow>
      {form && (
        <CihazFormu baslik="Cihaz ekle" tur={form.tur} bina={form.bina} kodVar baslangic={form.baslangic}
          modeller={katalog.filter((m) => m.tur === form.tur)} alanHatalari={form.alanHatalari}
          onKaydet={cihazKaydet} onVazgec={() => setForm(null)} />
      )}
    </MantiksalEylem.Provider>
  )
}

export default function Mantiksal() {
  const kampus = useKampus()
  const [panelAcik, setPanelAcik] = useState(true)
  const sim = useSimulasyon()
  // simülasyon açıkken yazma kapalı: kullanıcı senaryo renklerini gerçek durum sanıp üzerine yazmasın
  const yazilabilir = useYazilabilir(kampus) && !simulasyonAktif(sim)
  const sorgular = [useBinalar(kampus), useCihazlar(kampus), useTumBaglantilar(kampus), useUyarilar(kampus), useKatalogCihazlar(kampus)]
  const hata = sorgular.find((q) => q.error)?.error
  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={d.hata} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div>
  }
  if (sorgular.some((q) => q.isPending)) return <div className={d.yukleniyor}>Veriler yükleniyor…</div>
  const [binalar, cihazlar, baglantilar, uyari, katalog] = sorgular.map((q) => q.data)
  return (
    <div className={d.duzen}>
      <div className={d.gorunum}>
        <ReactFlowProvider>
          <Tuval binalar={binalar} cihazlar={cihazlar} baglantilar={baglantilar} uyarilar={uyari.uyarilar}
            katalog={katalog} yazilabilir={yazilabilir} />
        </ReactFlowProvider>
        <button className={d.panelDugme} onClick={() => setPanelAcik((a) => !a)} aria-expanded={panelAcik}
          aria-label={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'} title={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'}>
          {panelAcik ? '›' : '‹'}
        </button>
      </div>
      {panelAcik && <SeciliPaneli binalar={binalar} cihazlar={cihazlar} baglantilar={baglantilar} uyarilar={uyari.uyarilar}
        katalog={katalog} yazilabilir={yazilabilir} />}
    </div>
  )
}

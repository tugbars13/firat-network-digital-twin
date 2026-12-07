// Mantıksal topoloji ekranı (H3 P2, okuma; ADR-027). Packet Tracer benzeri görünüm: cihazlar ve kablolar.
//
// Akış: veriler (bina, cihaz, BÜTÜN bağlantılar, uyarılar) → alan/yerlesim.js (saf: düğüm ve kenar listesi) →
// React Flow çizer. Ekranın tuttuğu tek durum hangi binaların ve hangi AP sayaçlarının açık olduğudur;
// seçili öğe adreste (?secili=KOD), Harita ve 3B ile ortaktır.
// Performans (K7): gruplar varsayılan kapalı (ilk açılışta 25 düğüm), düğümler memo, yalnız ekrandakiler çizilir.
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Background, Controls, MiniMap, Panel, ReactFlow, ReactFlowProvider, useReactFlow } from '@xyflow/react'
import '@xyflow/react/dist/style.css'
import { useBinalar, useCihazlar, useTumBaglantilar, useUyarilar } from '../../api/sorgular.js'
import { hataGosterimi } from '../../alan/hata_esleme.js'
import { mantiksalGorunum } from '../../alan/yerlesim.js'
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

function Tuval({ binalar, cihazlar, baglantilar, uyarilar }) {
  const [secili, setSecili] = useSecili()
  const rf = useReactFlow()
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
  const eylem = useMemo(() => ({ grupDegistir, apDegistir }), [grupDegistir, apDegistir])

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

  const nodes = useMemo(() => gorunum.nodes.map((n) =>
    (n.id === secili || n.id === `grup:${secili}` ? { ...n, selected: true } : n)), [gorunum.nodes, secili])
  const edges = useMemo(() => gorunum.edges.map((e) => {
    const seciliMi = !!secili && e.data.kodlar.includes(secili)
    return {
      ...e, selected: seciliMi, style: kenarStili(e.data.stil, seciliMi), interactionWidth: 14,
      ...(e.data.sayi > 1 && !e.target.startsWith('ap:')
        ? { label: `×${e.data.sayi}`, labelStyle: { fill: '#E6EDF7', fontSize: 11 }, labelBgStyle: { fill: '#111A2E' } } : {}),
    }
  }), [gorunum.edges, secili])

  const o = gorunum.ozet
  return (
    <MantiksalEylem.Provider value={eylem}>
      <ReactFlow
        className={s.tuval} nodes={nodes} edges={edges} nodeTypes={DUGUM_TURLERI} colorMode="dark"
        fitView fitViewOptions={SIGDIR} minZoom={0.05} maxZoom={2} onlyRenderVisibleElements
        nodesDraggable={false} nodesConnectable={false} elementsSelectable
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
        <Panel position="bottom-left"><Lejant /></Panel>
      </ReactFlow>
    </MantiksalEylem.Provider>
  )
}

export default function Mantiksal() {
  const kampus = useKampus()
  const [panelAcik, setPanelAcik] = useState(true)
  const sorgular = [useBinalar(kampus), useCihazlar(kampus), useTumBaglantilar(kampus), useUyarilar(kampus)]
  const hata = sorgular.find((q) => q.error)?.error
  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={d.hata} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div>
  }
  if (sorgular.some((q) => q.isPending)) return <div className={d.yukleniyor}>Veriler yükleniyor…</div>
  const [binalar, cihazlar, baglantilar, uyari] = sorgular.map((q) => q.data)
  return (
    <div className={d.duzen}>
      <div className={d.gorunum}>
        <ReactFlowProvider>
          <Tuval binalar={binalar} cihazlar={cihazlar} baglantilar={baglantilar} uyarilar={uyari.uyarilar} />
        </ReactFlowProvider>
        <button className={d.panelDugme} onClick={() => setPanelAcik((a) => !a)} aria-expanded={panelAcik}
          aria-label={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'} title={panelAcik ? 'Yan paneli kapat' : 'Yan paneli aç'}>
          {panelAcik ? '›' : '‹'}
        </button>
      </div>
      {panelAcik && <SeciliPaneli binalar={binalar} cihazlar={cihazlar} baglantilar={baglantilar} uyarilar={uyari.uyarilar} />}
    </div>
  )
}

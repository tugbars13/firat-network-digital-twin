// Harita'daki bina adları (ADR-045). Kural 3B ile ortak: alan/etiket_yerlesimi.js.
//
// Neden Leaflet Tooltip değil? Bir binanın tek ipucu olabilir; o artık üzerine gelince çıkan TAM addır. Sabit ad ayrı bir
// harita bölmesinde (pane) düz yazıdır: ölçmesi ve gizlemesi kolay, tıklamayı engellemez.
import { useCallback, useEffect, useMemo, useRef } from 'react'
import { createPortal } from 'react-dom'
import { useMap, useMapEvents } from 'react-leaflet'
import { SEVIYE_BOY, SEVIYE_YAKINLIK_2B, binaPayi, gorunenEtiketler, seviyesi } from '../../alan/etiket_yerlesimi.js'
import { binaEtiketi } from '../../alan/bina_adi.js'

const BOLME = 'bina-etiketleri'
const EKVATOR_M_PX = 156543.03       // Web Mercator, yakınlık 0: ekvatorda 1 px kaç metre

// alanlar: {kod: m²}; secili: bina kodu ya da null
export default function Etiketler2B({ binalar, alanlar, secili }) {
  const map = useMap()
  const bolme = useMemo(() => {
    const b = map.getPane(BOLME) ?? map.createPane(BOLME)
    b.classList.add('leaflet-zoom-hide')           // yakınlaşma animasyonunda gizli; bitince yeni yerinde
    return b
  }, [map])
  const ogeler = useRef({})
  const liste = useMemo(() => binalar.map((b) => ({ kod: b.kod, metin: binaEtiketi(b), seviye: seviyesi(b), oncelik: b.etiket_onceligi ?? 2, yer: [b.enlem, b.boylam] }))
    .filter((e) => e.metin), [binalar])

  const yerlestir = useCallback(() => {
    const yakinlik = map.getZoom(), boyut = map.getSize()
    const adaylar = []
    for (const e of liste) {
      const el = ogeler.current[e.kod]
      if (!el || (e.kod !== secili && yakinlik < SEVIYE_YAKINLIK_2B[e.seviye])) continue
      const p = map.latLngToContainerPoint(e.yer), alan = alanlar[e.kod] ?? 0
      const pay = binaPayi(alan, 2 ** yakinlik / (EKVATOR_M_PX * Math.cos((e.yer[0] * Math.PI) / 180)))
      adaylar.push({ ...e, x: p.x, y: p.y, pay: { ust: pay, alt: pay, yan: pay }, genislik: el.offsetWidth, yukseklik: el.offsetHeight, alan, secili: e.kod === secili })
    }
    const gorunen = gorunenEtiketler(adaylar, { genislik: boyut.x, yukseklik: boyut.y })
    for (const e of adaylar) {
      if (!gorunen.has(e.kod)) continue
      const [dx, dy] = gorunen.get(e.kod), s = map.latLngToLayerPoint(e.yer)
      ogeler.current[e.kod].style.transform = `translate(${Math.round(s.x + dx - e.genislik / 2)}px, ${Math.round(s.y + dy - e.yukseklik / 2)}px)`
    }
    for (const e of liste) ogeler.current[e.kod]?.classList.toggle('gorunur', gorunen.has(e.kod))
  }, [map, liste, alanlar, secili])

  useEffect(() => {
    yerlestir()
    let iptal = false
    document.fonts?.ready.then(() => { if (!iptal) yerlestir() })      // yazı tipi sonradan gelirse genişlik değişir
    return () => { iptal = true }
  }, [yerlestir])
  useMapEvents({ moveend: yerlestir, zoomend: yerlestir, resize: yerlestir, viewreset: yerlestir })

  return createPortal(liste.map((e) => (
    <span key={e.kod} ref={(el) => { ogeler.current[e.kod] = el }} data-kod={e.kod} data-seviye={e.seviye}
      className={`bina-etiketi ${e.seviye === 1 || e.kod === secili ? 'ana' : ''} ${e.kod === secili ? 'secili' : ''}`}
      style={{ fontSize: SEVIYE_BOY[e.kod === secili ? 1 : e.seviye] }}>{e.metin}</span>
  )), bolme)
}

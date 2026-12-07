import { useEffect } from 'react'
import '../gorunum.css'
import { MapContainer, TileLayer, CircleMarker, Polyline, Tooltip, useMap } from 'react-leaflet'
import { DURUM_RENK } from '../../tasarim/renkler.js'

// Aynı iki bina arasındaki yedek hat, birincilin üstüne binmesin diye biraz kaydırılır
function kaydir([a, b], miktar) {
  const dy = b[0] - a[0], dx = b[1] - a[1]
  const n = Math.hypot(dx, dy) || 1
  const oy = (-dx / n) * miktar, ox = (dy / n) * miktar
  return [[a[0] + oy, a[1] + ox], [b[0] + oy, b[1] + ox]]
}

// Harita açılınca bütün binalar ekrana sığacak şekilde yakınlaşır
function Sigdir({ binalar }) {
  const map = useMap()
  useEffect(() => {
    if (binalar.length) map.fitBounds(binalar.map((b) => [b.enlem, b.boylam]), { padding: [40, 40] })
  }, [binalar, map])
  return null
}

// merkez: ilk açılış noktası (binaların ortalaması; Sigdir hemen hepsine sığdırır). veriMerkezi: koyu kenarla vurgulanır.
// Harita kutusunun boyutu değişince (yan panel aç/kapa, üst çubuk satır sayısı) Leaflet'e haber verir.
// Neden? Leaflet yalnız pencere boyutunu izler; kutu daralıp genişleyince karolar eksik ya da kayık kalırdı.
function BoyutIzle() {
  const map = useMap()
  useEffect(() => {
    const g = new ResizeObserver(() => map.invalidateSize())
    g.observe(map.getContainer())
    return () => g.disconnect()
  }, [map])
  return null
}

export default function Harita2B({ binalar, hatlar, binaYeri, kopan, secili, setSecili, toggleKopan, durum, merkez, veriMerkezi }) {
  return (
    <div className="harita">
      <MapContainer center={merkez} zoom={16} scrollWheelZoom style={{ height: '100%', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
        />
        <Sigdir binalar={binalar} />
        <BoyutIzle />
        {hatlar.map((l) => {
          const k = kopan.includes(l.kod)
          const yedek = l.yedek
          const cekirdek = l.tur === 'DIST_CORE'
          const yol = kaydir([binaYeri[l.a], binaYeri[l.b]], yedek ? 0.00008 : 0)
          return (
            <Polyline key={l.kod} positions={yol}
              pathOptions={{
                color: k ? '#D9534F' : cekirdek ? '#2F4B7C' : '#6B7A8F',
                weight: cekirdek ? 4 : 2.5, opacity: k ? 0.9 : 0.75,
                dashArray: k ? '2 7' : yedek ? '7 6' : null,
              }}
              eventHandlers={{ click: () => toggleKopan(l.kod) }}>
              <Tooltip sticky>
                <b>{l.kod}</b> · {l.kaynak} → {l.hedef}<br />
                {cekirdek ? 'Dağıtım–çekirdek' : 'Bina hattı'} · {yedek ? 'yedek' : 'birincil'} · {l.hiz_gbps} Gbps
                {l.uzunluk_m ? ` · ~${l.uzunluk_m} m (tahmini)` : ''}<br />
                <i>{k ? 'Tıkla: hattı onar' : 'Tıkla: hattı kopar'}</i>
              </Tooltip>
            </Polyline>
          )
        })}
        {binalar.map((b) => {
          const d = durum(b.kod)
          return (
            <CircleMarker key={b.kod} center={[b.enlem, b.boylam]}
              radius={Math.min(7 + b.ap / 8, 15)}
              pathOptions={{
                color: secili === b.kod ? '#111' : b.kod === veriMerkezi ? '#2F4B7C' : '#fff',
                weight: secili === b.kod ? 3 : 2, fillColor: DURUM_RENK[d], fillOpacity: 0.95,
              }}
              eventHandlers={{ click: () => setSecili(b.kod) }}>
              <Tooltip direction="top" offset={[0, -8]} permanent className="etiket">{b.kod}</Tooltip>
            </CircleMarker>
          )
        })}
      </MapContainer>
      <div className="lejant">
        <div><span className="nokta" style={{ background: DURUM_RENK.ayakta }} />Ayakta</div>
        <div><span className="nokta" style={{ background: DURUM_RENK.kismi }} />Kısmi</div>
        <div><span className="nokta" style={{ background: DURUM_RENK.cevrimdisi }} />Çevrimdışı</div>
        <div><span className="cizgi kalin" />Dağıtım–çekirdek</div>
        <div><span className="cizgi" />Bina hattı (birincil)</div>
        <div><span className="cizgi kesik" />Yedek hat</div>
      </div>
    </div>
  )
}

import { useEffect } from 'react'
import { MapContainer, TileLayer, CircleMarker, Polyline, Tooltip, useMap } from 'react-leaflet'
import { DURUM_RENK } from './sabitler.js'

const MERKEZ = [38.6775, 39.1965]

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

export default function Harita2B({ binalar, hatlar, binaYeri, kopan, secili, setSecili, toggleKopan, durum }) {
  return (
    <div className="harita">
      <MapContainer center={MERKEZ} zoom={16} scrollWheelZoom style={{ height: '100%', width: '100%' }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> &copy; <a href="https://carto.com/attributions">CARTO</a>'
          url="https://{s}.basemaps.cartocdn.com/light_all/{z}/{x}/{y}{r}.png"
        />
        <Sigdir binalar={binalar} />
        {hatlar.map((l) => {
          const k = kopan.includes(l.link_id)
          const yedek = l.primary_or_backup === 'BACKUP'
          const cekirdek = l.link_type === 'DIST_CORE'
          const yol = kaydir([binaYeri[l.a], binaYeri[l.b]], yedek ? 0.00008 : 0)
          return (
            <Polyline key={l.link_id} positions={yol}
              pathOptions={{
                color: k ? '#D9534F' : cekirdek ? '#2F4B7C' : '#6B7A8F',
                weight: cekirdek ? 4 : 2.5, opacity: k ? 0.9 : 0.75,
                dashArray: k ? '2 7' : yedek ? '7 6' : null,
              }}
              eventHandlers={{ click: () => toggleKopan(l.link_id) }}>
              <Tooltip sticky>
                <b>{l.link_id}</b> · {l.source_device} → {l.target_device}<br />
                {cekirdek ? 'Dağıtım–çekirdek' : 'Bina hattı'} · {yedek ? 'yedek' : 'birincil'} · {l.bandwidth_gbps} Gbps
                {l.fiber_length_m ? ` · ~${l.fiber_length_m} m (tahmini)` : ''}<br />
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
                color: secili === b.kod ? '#111' : b.kod === 'BIDB' ? '#2F4B7C' : '#fff',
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

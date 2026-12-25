// 2B Harita'nın kablo katmanları (ADR-041). Ne çizileceğine alan/kablo_yolu.js karar verir; burada yalnız Leaflet'e çevrilir.
// Parlama CSS'tedir (gorunum.css: .kablo-hale, yalnız opaklık; prefers-reduced-motion'da sabit).
import { Fragment } from 'react'
import { CircleMarker, Polyline, Tooltip } from 'react-leaflet'
import { KABLO_KENARI, KILIF_RENGI, PARLAK_RENGI, hatKalinligi, hatOpakligi, hatRengi, kabloCinsi } from '../../alan/kablo_renkleri.js'

// kablo: { hatlar: [{hat, yol, durum}], cizgiler, rogarlar } (yerel metre); latLng: [doğu, kuzey] → [enlem, boylam]
export function BinalarArasi({ kablo, latLng, kopan, toggleKopan }) {
  return (
    <>
      {kablo.cizgiler.map(({ anahtar, hat, durum, yol }) => {
        const yer = yol.map(latLng)
        const kalin = hatKalinligi(hat.hiz_gbps)
        const kesik = hat.yedek ? '8 7' : null
        const ortak = { interactive: false, lineCap: 'butt' }
        return (
          <Fragment key={`${anahtar}:${durum}`}>
            {(durum === 'parlak' || durum === 'secili') && <Polyline positions={yer} {...ortak} className="kablo-hale" pathOptions={{ color: durum === 'secili' ? hatRengi(hat, durum) : PARLAK_RENGI, weight: kalin + 9 }} />}
            <Polyline positions={yer} {...ortak} pathOptions={{ color: KABLO_KENARI, weight: kalin + 2.5, opacity: hatOpakligi(hat, durum) * 0.8, dashArray: kesik }} />
            <Polyline positions={yer} {...ortak} className={`kablo kablo-${durum}`}
              pathOptions={{ color: hatRengi(hat, durum), weight: kalin, opacity: hatOpakligi(hat, durum), dashArray: kesik }} />
          </Fragment>
        )
      })}
      {kablo.rogarlar.map((p) => (
        <CircleMarker key={p.join()} center={latLng(p)} radius={3.2} interactive={false} className="rogar-isareti"
          pathOptions={{ color: '#E6EDF7', weight: 1.2, fillColor: KABLO_KENARI, fillOpacity: 1 }} />
      ))}
      {/* Tıklama ve ipucu: hat başına görünmez, geniş çizgi (görünen çizgiler ortak yolda birleştirildiği için ayrı) */}
      {kablo.hatlar.map(({ hat: l, yol }) => (
        <Polyline key={`tik-${l.kod}`} positions={yol.map(latLng)} pathOptions={{ weight: 14, opacity: 0 }}
          eventHandlers={{ click: () => toggleKopan(l.kod) }}>
          <Tooltip sticky>
            <b>{l.kod}</b> · {l.kaynak} → {l.hedef}<br />
            {l.tur === 'DIST_CORE' ? 'Dağıtım–çekirdek' : 'Bina hattı'} · {l.yedek ? 'yedek' : 'birincil'} · {l.hiz_gbps} Gbps
            {l.uzunluk_m ? ` · ~${l.uzunluk_m} m (tahmini)` : ''}<br />
            <i>{kopan.includes(l.kod) ? 'Tıkla: hattı onar' : 'Tıkla: hattı kopar'}</i>
          </Tooltip>
        </Polyline>
      ))}
    </>
  )
}

// Seçili binanın içi (şematik): binaların üstünde çizilir
export function BinaIci({ sema, latLng }) {
  return (
    <>
      {sema.kablolar.map((k) => {
        const cins = kabloCinsi(k.kablo_turu)
        return <Polyline key={k.kod} positions={[k.a, k.b].map((d) => latLng([d.x, d.y]))} interactive={false} className="kablo-ici"
          pathOptions={{ color: KILIF_RENGI[cins], weight: cins === 'bakir' ? 1 : 2.5, opacity: 0.95 }} />
      })}
      {sema.dugumler.map((d) => (
        <CircleMarker key={d.kod} center={latLng([d.x, d.y])} radius={d.tur === 'AP' ? 1.6 : 3} interactive={false}
          pathOptions={{ color: KABLO_KENARI, weight: 1, fillColor: d.tur === 'AP' ? KILIF_RENGI.bakir : '#E6EDF7', fillOpacity: 1 }} />
      ))}
    </>
  )
}

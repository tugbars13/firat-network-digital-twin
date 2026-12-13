// Bina kenar çizgileri (14 Aralık, 3B Seviye 1): bütün binaların üst çevresi ve köşe dikmeleri TEK çizgi geometrisinde.
// Neden? Krem cepheler kuş bakışında birbirine ve zemine karışıyordu; ince koyu bir kenar şekli okutur (mimari
// maketlerdeki "kenar vurgusu"). Neden tek geometri? ~330 binada bina başına bir çizgi nesnesi 330 çizim çağrısı olurdu.
// Köşe dikmesi yalnız gerçekten dönen köşelere (KOSE_ESIGI_DERECE) konur: OSM şekillerinde düz kenar üstünde ara noktalar
// olabiliyor; her noktaya dikme çizilirse cephe çizgili görünür.
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import { koseMi } from '../../alan/sahne3b.js'
import { SAHNE_3B } from '../../tasarim/renkler.js'

export default function Kenarlar({ binalar, gece }) {
  const geometri = useMemo(() => {
    const nokta = []
    binalar.forEach((v) => v.parcalar.forEach((p) => {
      if (p.cam) return
      const h = p.yukseklik + 0.02
      const r = p.disYerel
      for (let i = 0; i < r.length; i++) {
        const [x0, y0] = r[i], [x1, y1] = r[(i + 1) % r.length]
        nokta.push(x0, h, -y0, x1, h, -y1)                                      // üst çevre
        if (koseMi(r[(i - 1 + r.length) % r.length], r[i], r[(i + 1) % r.length])) nokta.push(x0, 0.05, -y0, x0, h, -y0)
      }
    }))
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.Float32BufferAttribute(nokta, 3))
    return g
  }, [binalar])
  useEffect(() => () => geometri.dispose(), [geometri])
  return (
    <lineSegments geometry={geometri} raycast={() => null}>
      <lineBasicMaterial color={gece ? '#0B0E12' : SAHNE_3B.kenar} transparent opacity={gece ? 0.6 : 0.32} />
    </lineSegments>
  )
}

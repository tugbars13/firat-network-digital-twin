import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, Billboard } from '@react-three/drei'
import * as THREE from 'three'
import { SEVIYE_BOY, SEVIYE_ORAN_3B, binaPayi, gorunenEtiketler } from '../../alan/etiket_yerlesimi.js'
import { SAHNE_3B } from '../../tasarim/renkler.js'
// Türkçe harfler tam, internetsiz (docs/araclar/yazi_tipi_birlestir.py)
import ORTA from '../../tasarim/yazi/inter-500.woff?url'
import YARI_KALIN from '../../tasarim/yazi/inter-600.woff?url'

const SATIR = 1.2            // kutu yüksekliği / yazı boyu
const HALO = 0.13            // kenar kalınlığı / yazı boyu

// 3B bina adları (ADR-045). Kural 2B ile ortak: alan/etiket_yerlesimi.js. Kutu yok, halo var (gece beyaz yazı + koyu kenar,
// gündüz tersi); ekrandaki boy uzaklıktan bağımsız; etiket binasının üstünde, doluysa altında, sağında ya da solunda.
// liste: [{kod, metin, seviye, oncelik, alan, pos}]; genelMesafe: "Tüm kampüs" bakışında kamera uzaklığı, m; secili: her zaman görünen ve en önde çizilen bina.
// onGorunurDegis(kodlar, kutular): görünen küme DEĞİŞİNCE çağrılır (her karede değil); sahne bunu kabın data- niteliklerine
// yazar, Playwright oradan okur (canvas içi DOM'da görünmez).
export default function Etiketler({ liste, genelMesafe, secili = null, gece = false, onGorunurDegis }) {
  const renkler = SAHNE_3B.etiket[gece ? 'gece' : 'gunduz']
  const gruplar = useRef([])
  const yazilar = useRef([])        // grubun içinde yazının konumu (üst/alt/sağ/sol)
  const enler = useRef({})          // metin → ölçülmüş genişlik (yazı boyu 1 iken); yazı hazır olunca dolar
  const sonAnahtar = useRef('')
  const yerler = useMemo(() => liste.map((l) => new THREE.Vector3(...l.pos)), [liste])
  const gecici = useMemo(() => ({ yon: new THREE.Vector3(), v: new THREE.Vector3() }), [])

  useFrame(({ camera, size }) => {
    const birimPx = (2 * Math.tan((camera.fov * Math.PI) / 360)) / size.height      // 1 m derinlikte 1 px kaç birim
    camera.getWorldDirection(gecici.yon)
    const adaylar = []
    liste.forEach((l, i) => {
      const grup = gruplar.current[i], one = l.kod === secili
      if (!grup) return
      grup.visible = false
      const en = enler.current[`${l.metin}|${one || l.seviye === 1}`]
      if (!en || (!one && camera.position.distanceTo(yerler[i]) > SEVIYE_ORAN_3B[l.seviye] * genelMesafe)) return
      const derinlik = gecici.v.copy(yerler[i]).sub(camera.position).dot(gecici.yon)
      if (derinlik <= camera.near) return
      const boy = SEVIYE_BOY[one ? 1 : l.seviye]
      grup.scale.setScalar(boy * birimPx * derinlik)
      const p = gecici.v.copy(yerler[i]).project(camera)
      const pay = binaPayi(l.alan, 1 / (birimPx * derinlik))
      adaylar.push({ kod: l.kod, i, boy, seviye: l.seviye, oncelik: l.oncelik, alan: l.alan, secili: one, genislik: en * boy, yukseklik: boy * SATIR,
        pay: { ust: 0, alt: pay, yan: pay },                             // çapa zaten çatının üstünde
        x: (p.x * 0.5 + 0.5) * size.width, y: (-p.y * 0.5 + 0.5) * size.height })
    })
    const gorunen = gorunenEtiketler(adaylar, { genislik: size.width, yukseklik: size.height })
    const cizilen = adaylar.filter((e) => gorunen.has(e.kod))
    cizilen.forEach((e) => {
      const [dx, dy] = gorunen.get(e.kod)
      yazilar.current[e.i].position.set(dx / e.boy, -dy / e.boy, 0)      // grubun 1 birimi = yazı boyu
      gruplar.current[e.i].visible = true
    })
    const anahtar = [...gorunen.keys()].sort().join(',')
    if (anahtar !== sonAnahtar.current) {
      sonAnahtar.current = anahtar
      onGorunurDegis?.(anahtar, cizilen.map((e) => [e.kod, e.x + gorunen.get(e.kod)[0], e.y + gorunen.get(e.kod)[1], e.genislik, e.yukseklik].map((v) => (typeof v === 'number' ? Math.round(v) : v))))
    }
  })

  return liste.map((l, i) => {
    const one = l.kod === secili, ana = one || l.seviye === 1
    return (
      <group key={l.kod} ref={(el) => { gruplar.current[i] = el }} position={l.pos} visible={false}>
        <Billboard>
          {/* Derinlik testsiz: yazı başka binanın arkasında kaybolmasın */}
          <Text ref={(el) => { yazilar.current[i] = el }} font={ana ? YARI_KALIN : ORTA} fontSize={1} anchorX="center" anchorY="middle" color={renkler.yazi}
            outlineWidth={HALO} outlineColor={renkler.halo} renderOrder={one ? 10002 : 10000}
            onSync={(t) => { const b = t.textRenderInfo?.blockBounds; if (b) enler.current[`${l.metin}|${ana}`] = b[2] - b[0] + 2 * HALO }}>
            {l.metin}
            <meshBasicMaterial attach="material" depthTest={false} depthWrite={false} fog={false} toneMapped={false} transparent />
          </Text>
        </Billboard>
      </group>
    )
  })
}

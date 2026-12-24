import { useMemo, useRef, useLayoutEffect } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { hatKavisi } from '../../alan/sahne3b.js'

const PARCACIK_SAYISI = 14

// 14 Aralık: tek tık hattı SEÇER (onClick), koparmaz; koparma yan paneldeki "Arıza simüle et" düğmesiyledir (Mantıksal P4 ile
// aynı). Çift tık da yalnız seçer (onDoubleClick): olay burada durdurulur ki arkadaki binanın çift tığı (uçuş) tetiklenmesin.
// secili: seçili hat açık mavi ve tam opak çizilir.
const SECILI_RENK = '#7DB4FF'

export default function Hat({ hat, p1, p2, kesildi, secili = false, hoverli, gece, onClick, onDoubleClick, onHoverDegis }) {
  const matRef = useRef()
  const ilk = useRef(false)
  const parcaRef = useRef()
  const cekirdek = hat.tur === 'DIST_CORE'
  const yedek = hat.yedek
  const renkHex = kesildi ? '#D9534F' : secili ? SECILI_RENK : cekirdek ? '#2F4B7C' : yedek ? '#9AA6B4' : '#6B7A8F'
  const hedefRenk = useMemo(() => new THREE.Color(renkHex), [renkHex])

  // Kavis yüksekliği mesafeyle orantılı — binaların çatısından belirgin şekilde yukarı kalkar (alan/sahne3b.js: hatKavisi)
  const curve = useMemo(() => {
    const { orta } = hatKavisi(p1, p2)
    return new THREE.QuadraticBezierCurve3(new THREE.Vector3(...p1), new THREE.Vector3(...orta), new THREE.Vector3(...p2))
  }, [p1, p2])

  const yaricap = (cekirdek ? 2.6 : yedek ? 0.9 : 1.5) * (secili ? 1.4 : 1)
  const gecirgenlik = secili ? 1 : yedek ? 0.5 : 0.88
  const geometry = useMemo(() => !kesildi && new THREE.TubeGeometry(curve, 24, yaricap, 6, false), [curve, yaricap, kesildi])

  const kesikNoktalari = useMemo(() => kesildi && curve.getPoints(30), [curve, kesildi])
  const kesikGeo = useMemo(() => {
    if (!kesikNoktalari) return null
    const g = new THREE.BufferGeometry().setFromPoints(kesikNoktalari)
    g.computeBoundingSphere()
    return g
  }, [kesikNoktalari])

  useLayoutEffect(() => {
    if (matRef.current && !ilk.current) { matRef.current.color.copy(hedefRenk); ilk.current = true }
  }, [hedefRenk])
  useFrame(({ clock }) => {
    if (matRef.current) matRef.current.color.lerp(hedefRenk, 0.08)
    if (parcaRef.current && !kesildi) {
      const hiz = cekirdek ? 0.22 : 0.14
      for (let i = 0; i < PARCACIK_SAYISI; i++) {
        const t = (clock.elapsedTime * hiz + i / PARCACIK_SAYISI) % 1
        const pos = curve.getPointAt(t)
        const m = new THREE.Matrix4().makeTranslation(pos.x, pos.y, pos.z)
        parcaRef.current.setMatrixAt(i, m)
      }
      parcaRef.current.instanceMatrix.needsUpdate = true
    }
  })

  const olayNesnesi = (
    <>
      {geometry && (
        <mesh geometry={geometry}
          onClick={(e) => { e.stopPropagation(); onClick(e) }}
          onDoubleClick={(e) => { e.stopPropagation(); onDoubleClick?.(e) }}
          onPointerOver={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
          onPointerMove={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
          onPointerOut={(e) => { e.stopPropagation(); onHoverDegis(e, false) }}>
          <meshStandardMaterial ref={matRef} roughness={0.45} metalness={0.15}
            transparent opacity={hoverli ? Math.min(1, gecirgenlik + 0.15) : gecirgenlik}
            emissive={gece ? renkHex : '#000000'} emissiveIntensity={gece ? 0.5 : 0} />
        </mesh>
      )}
      {!kesildi && (
        <instancedMesh ref={parcaRef} args={[null, null, PARCACIK_SAYISI]}>
          <sphereGeometry args={[Math.max(1.1, yaricap * 0.85), 8, 8]} />
          <meshBasicMaterial color={gece ? '#FFE9A8' : '#FFFFFF'} transparent opacity={0.95} toneMapped={false} />
        </instancedMesh>
      )}
    </>
  )

  if (!kesildi) return olayNesnesi

  return (
    <group
      onClick={(e) => { e.stopPropagation(); onClick(e) }}
      onDoubleClick={(e) => { e.stopPropagation(); onDoubleClick?.(e) }}
      onPointerOver={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
      onPointerMove={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
      onPointerOut={(e) => { e.stopPropagation(); onHoverDegis(e, false) }}
    >
      {/* Tıklama/hover isabetini kolaylaştırmak için görünmez kalın boru */}
      <mesh geometry={new THREE.TubeGeometry(curve, 24, Math.max(2, yaricap), 6, false)} visible={false} />
      <line ref={(obj) => obj && obj.computeLineDistances()} geometry={kesikGeo}>
        <lineDashedMaterial color={renkHex} dashSize={3.2} gapSize={2.2} transparent opacity={hoverli ? 1 : 0.95} />
      </line>
    </group>
  )
}

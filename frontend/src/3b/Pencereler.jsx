import { useLayoutEffect, useRef, useMemo } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'

// Bütün binaların bütün pencereleri TEK InstancedMesh'te — yüzlerce pencere, tek çizim çağrısı.
// Uzaktan onlarca küçük düz pencere, ekranda moiré/karıncalanma yapar; bu yüzden basit bir LOD
// uygulanır: kamera kampüs merkezinden belirli bir mesafeden uzaktaysa pencereler tamamen
// gizlenir (duvar rengi zaten uzaktan yeterli okunurluğu sağlar).
export default function Pencereler({ konumlar, gece, merkez3B, esikMesafe }) {
  const ref = useRef()
  const merkezVec = useMemo(() => new THREE.Vector3(...(merkez3B || [0, 0, 0])), [merkez3B])
  const renkler = useMemo(() => konumlar.map(() => 0.6 + Math.random() * 0.4), [konumlar.length])

  useFrame(({ camera }) => {
    if (ref.current) ref.current.visible = camera.position.distanceTo(merkezVec) < esikMesafe
  })

  useLayoutEffect(() => {
    if (!ref.current) return
    const q = new THREE.Quaternion()
    konumlar.forEach((p, i) => {
      q.setFromEuler(new THREE.Euler(0, p.rotY, 0))
      const m = new THREE.Matrix4().compose(new THREE.Vector3(...p.pos), q, new THREE.Vector3(1, 1, 1))
      ref.current.setMatrixAt(i, m)
      const parlaklik = gece ? renkler[i] : 1
      const renk = gece ? new THREE.Color('#FFD37A').multiplyScalar(parlaklik) : new THREE.Color(p.renk || '#5E6B78')
      ref.current.setColorAt(i, renk)
    })
    ref.current.instanceMatrix.needsUpdate = true
    if (ref.current.instanceColor) ref.current.instanceColor.needsUpdate = true
  }, [konumlar, gece, renkler])

  if (!konumlar.length) return null
  return (
    <instancedMesh ref={ref} args={[null, null, konumlar.length]}>
      <planeGeometry args={[1.5, 1.5]} />
      <meshBasicMaterial side={THREE.DoubleSide} toneMapped={false} />
    </instancedMesh>
  )
}

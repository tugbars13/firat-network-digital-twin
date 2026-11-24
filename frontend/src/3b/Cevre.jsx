import { useMemo, useRef, useLayoutEffect } from 'react'
import { Grid } from '@react-three/drei'
import * as THREE from 'three'
import { agacYerlesimi } from './geo3d.js'

// Low-poly ağaç: tek bir gövde + tek bir yaprak külahı. Instancing ile yüzlerce tanesi tek çizimde gider.
function Agaclar({ noktalar, gece }) {
  const govdeRef = useRef()
  const yaprakRef = useRef()
  useLayoutEffect(() => {
    noktalar.forEach((n, i) => {
      const govdeM = new THREE.Matrix4().compose(
        new THREE.Vector3(n.x, 2.1 * n.olcek, n.y),
        new THREE.Quaternion(),
        new THREE.Vector3(n.olcek, n.olcek, n.olcek)
      )
      govdeRef.current.setMatrixAt(i, govdeM)
      const yaprakM = new THREE.Matrix4().compose(
        new THREE.Vector3(n.x, 5.6 * n.olcek, n.y),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, n.donus, 0)),
        new THREE.Vector3(n.olcek, n.olcek, n.olcek)
      )
      yaprakRef.current.setMatrixAt(i, yaprakM)
    })
    govdeRef.current.instanceMatrix.needsUpdate = true
    yaprakRef.current.instanceMatrix.needsUpdate = true
  }, [noktalar])

  return (
    <>
      <instancedMesh ref={govdeRef} args={[null, null, noktalar.length]} castShadow>
        <cylinderGeometry args={[0.35, 0.5, 4.2, 6]} />
        <meshStandardMaterial color="#8B6A4A" roughness={0.9} />
      </instancedMesh>
      <instancedMesh ref={yaprakRef} args={[null, null, noktalar.length]} castShadow>
        <coneGeometry args={[2.8, 6, 7]} />
        <meshStandardMaterial color={gece ? '#2E4A33' : '#5E9568'} roughness={0.85} />
      </instancedMesh>
    </>
  )
}

export default function Cevre({ merkezX, merkezZ, boyut, disla, gece }) {
  const yollar = useMemo(() => ([
    { uzunluk: boyut * 0.85, genislik: 15, pos: [merkezX, merkezZ], rot: 0 },
    { uzunluk: boyut * 0.42, genislik: 13, pos: [merkezX - boyut * 0.18, merkezZ + boyut * 0.12], rot: Math.PI / 2.3 },
    { uzunluk: boyut * 0.38, genislik: 13, pos: [merkezX + boyut * 0.16, merkezZ - boyut * 0.1], rot: Math.PI / 2.6 },
  ]), [merkezX, merkezZ, boyut])

  const yesilAlanlar = useMemo(() => ([
    { x: merkezX - boyut * 0.22, z: merkezZ - boyut * 0.2, r: boyut * 0.1 },
    { x: merkezX + boyut * 0.24, z: merkezZ + boyut * 0.18, r: boyut * 0.09 },
    { x: merkezX + boyut * 0.05, z: merkezZ - boyut * 0.24, r: boyut * 0.07 },
  ]), [merkezX, merkezZ, boyut])

  const agacNoktalari = useMemo(
    () => agacYerlesimi(
      { minX: merkezX - boyut * 0.42, maxX: merkezX + boyut * 0.42, minY: merkezZ - boyut * 0.42, maxY: merkezZ + boyut * 0.42 },
      disla, 110, 1337
    ),
    [merkezX, merkezZ, boyut, disla]
  )

  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[merkezX, -0.1, merkezZ]} receiveShadow>
        <planeGeometry args={[boyut, boyut]} />
        <meshStandardMaterial color={gece ? '#3A4048' : '#F1F3F5'} roughness={1} />
      </mesh>
      {/* drei'nin Grid'i kendi shader'ında XY düzlemini XZ'ye (zemine) çevirir — BURAYA ayrıca
          rotation verilirse çift dönüş olur ve ızgara dikey bir duvar gibi durur. Rotation YOK. */}
      <Grid
        position={[merkezX, 0.01, merkezZ]}
        args={[boyut, boyut]}
        cellSize={25} cellThickness={0.6} cellColor={gece ? '#4B525C' : '#C3C9CE'}
        sectionSize={100} sectionThickness={1.4} sectionColor={gece ? '#5C6670' : '#9AA4AD'}
        fadeDistance={boyut * 0.9} fadeStrength={1.4} followCamera={false} infiniteGrid={false}
      />

      {yollar.map((y, i) => (
        <mesh key={`yol-${i}`} rotation={[-Math.PI / 2, 0, y.rot]} position={[y.pos[0], 0.04, y.pos[1]]} receiveShadow>
          <planeGeometry args={[y.uzunluk, y.genislik]} />
          <meshStandardMaterial color={gece ? '#2B2E33' : '#D7D5CF'} roughness={1}
            polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-1} />
        </mesh>
      ))}

      {yesilAlanlar.map((y, i) => (
        <mesh key={`yesil-${i}`} rotation={[-Math.PI / 2, 0, 0]} position={[y.x, 0.08, y.z]} receiveShadow>
          <circleGeometry args={[y.r, 32]} />
          <meshStandardMaterial color={gece ? '#3D4F40' : '#C9DCC4'} roughness={1}
            polygonOffset polygonOffsetFactor={-2} polygonOffsetUnits={-2} />
        </mesh>
      ))}

      <Agaclar noktalar={agacNoktalari} gece={gece} />
    </>
  )
}

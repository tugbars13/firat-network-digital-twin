import { useMemo, useRef, useLayoutEffect } from 'react'
import { Grid, Line } from '@react-three/drei'
import * as THREE from 'three'
import { agacYerlesimi } from './geo3d.js'
import { noktaIcinde, sinirKutusu } from '../../alan/sahne3b.js'
import { SAHNE_3B } from '../../tasarim/renkler.js'

const SINIR_RENK = '#22C55E' // 2B Harita'daki kampüs sınırıyla aynı yeşil
// Zemin adaçayı-gri (14 Aralık, Seviye 1): krem binalardan ve gökyüzünden ayrı ton

// Low-poly ağaç: tek bir gövde + tek bir yaprak külahı. Instancing ile yüzlerce tanesi tek çizimde gider.
export function Agaclar({ noktalar, gece }) {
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

// Kampüs sınırı varsa (OSM'den aktarılan kampüs): zemin sınırın kendi şeklidir, kenarında yeşil çizgi; ağaçlar
// sınırın içinde. Kare zemin, ızgara, yollar ve yeşil daireler çizilmez: onlar sınırı bilinmeyen kampüs için
// süs (gerçek yol ya da park verisi değil) ve 2,5 km'lik bir kampüste dev bir kare gibi görünüyordu.
function SinirZemini({ halkalar, disla, gece, agacsiz }) {
  // halkalar: [[[doğu, kuzey], ...], ...]; dünyada x = doğu, z = -kuzey
  const sekiller = useMemo(
    () => halkalar.map((h) => new THREE.ShapeGeometry(new THREE.Shape(h.map(([x, y]) => new THREE.Vector2(x, y))))),
    [halkalar]
  )
  const agacNoktalari = useMemo(() => {
    if (agacsiz) return []          // gerçek zemin varsa ağaçlar orman/yeşil alanlara dikilir (Zemin.jsx)
    const xz = halkalar.map((h) => h.map(([x, y]) => [x, -y]))
    const k = sinirKutusu(xz.flat())
    return agacYerlesimi(k, disla, 220, 1337).filter((n) => xz.some((h) => noktaIcinde([n.x, n.y], h)))
  }, [halkalar, disla, agacsiz])
  return (
    <>
      {sekiller.map((g, i) => (
        // Derinlik YAZMAZ ve önce çizilir (renderOrder -1): uzaktan bakınca altındaki/üstündeki düz katmanlarla
        // (sınır dışı taban, OSM zemini) derinlik çakışması (yatay çizgili titreşme) olmasın (Seviye 2, 14 Aralık)
        <mesh key={`zemin-${i}`} geometry={g} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.1, 0]} receiveShadow
          renderOrder={-1}>
          <meshStandardMaterial color={gece ? SAHNE_3B.zemin.gece : SAHNE_3B.zemin.gunduz} roughness={1} depthWrite={false} />
        </mesh>
      ))}
      {halkalar.map((h, i) => (
        <Line key={`sinir-${i}`} points={[...h, h[0]].map(([x, y]) => [x, 0.15, -y])} color={SINIR_RENK} lineWidth={2.5} />
      ))}
      <Agaclar noktalar={agacNoktalari} gece={gece} />
    </>
  )
}

export default function Cevre({ merkezX, merkezZ, boyut, disla, gece, sinirYerel = [], agacsiz = false }) {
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

  if (sinirYerel.length) return <SinirZemini halkalar={sinirYerel} disla={disla} gece={gece} agacsiz={agacsiz} />

  return (
    <>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[merkezX, -0.1, merkezZ]} receiveShadow>
        <planeGeometry args={[boyut, boyut]} />
        <meshStandardMaterial color={gece ? SAHNE_3B.zemin.gece : SAHNE_3B.zemin.gunduz} roughness={1} />
      </mesh>
      {/* drei'nin Grid'i kendi shader'ında XY düzlemini XZ'ye (zemine) çevirir — BURAYA ayrıca
          rotation verilirse çift dönüş olur ve ızgara dikey bir duvar gibi durur. Rotation YOK. */}
      <Grid
        position={[merkezX, 0.01, merkezZ]}
        args={[boyut, boyut]}
        cellSize={25} cellThickness={0.6} cellColor={gece ? '#4B525C' : '#B7C0AE'}
        sectionSize={100} sectionThickness={1.4} sectionColor={gece ? '#5C6670' : '#A3AD99'}
        fadeDistance={boyut * 0.9} fadeStrength={1.4} followCamera={false} infiniteGrid={false}
      />

      {yollar.map((y, i) => (
        <mesh key={`yol-${i}`} rotation={[-Math.PI / 2, 0, y.rot]} position={[y.pos[0], 0.04, y.pos[1]]} receiveShadow>
          <planeGeometry args={[y.uzunluk, y.genislik]} />
          <meshStandardMaterial color={gece ? '#2B2E33' : '#A9ADA6'} roughness={1}
            polygonOffset polygonOffsetFactor={-1} polygonOffsetUnits={-1} />
        </mesh>
      ))}

      {yesilAlanlar.map((y, i) => (
        <mesh key={`yesil-${i}`} rotation={[-Math.PI / 2, 0, 0]} position={[y.x, 0.08, y.z]} receiveShadow>
          <circleGeometry args={[y.r, 32]} />
          <meshStandardMaterial color={gece ? '#3D4F40' : '#B4C9A6'} roughness={1}
            polygonOffset polygonOffsetFactor={-2} polygonOffsetUnits={-2} />
        </mesh>
      ))}

      <Agaclar noktalar={agacNoktalari} gece={gece} />
    </>
  )
}

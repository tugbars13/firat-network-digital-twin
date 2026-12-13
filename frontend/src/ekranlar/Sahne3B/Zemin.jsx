// 3B zemin katmanları (Seviye 2, 14 Aralık): OSM yolları, yeşil alan, orman, spor sahası, otopark, su; sınırın dışı
// soluk bir örtüyle bastırılır; ağaçlar orman ve yeşil alanlara dikilir. Yalnız görüntü (veri backend'de
// kampus.ek["zemin"], hesap alan/zemin3b.js'te).
//
// Performans: her sınıf en fazla iki ağ (alanlar + şeritler) → ~12 çizim çağrısı; 643 yol tek şerit geometrisi.
// Katmanlar derinlik YAZMAZ (depthWrite false) ve renderOrder ile üst üste dizilir: aynı düzleme yakın yüzeyler
// uzaktan bakınca titreşmesin (z-fighting) diye milimetrik yükseklik farkına güvenilmez. Binalar önce çizilir
// (renderOrder 0), katmanlar derinlik TESTİ yaptığı için bina altında kalan yol görünmez. Taban düzlemleri de
// derinlik yazmaz ve en önce çizilir (-2 dış taban, -1 sınır içi taban: Cevre.jsx).
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import { DISARI_ORTU_OPAKLIK, ZEMIN_3B } from '../../tasarim/renkler.js'
import { agacDagilimi, seritUcgenleri } from '../../alan/zemin3b.js'
import { noktaIcinde } from '../../alan/sahne3b.js'
import { sozdeRastgele } from './geo3d.js'
import { Agaclar } from './Cevre.jsx'

const sekil = (halkalar) => {
  const s = new THREE.Shape(halkalar[0].map(([x, y]) => new THREE.Vector2(x, y)))
  s.holes = halkalar.slice(1).map((h) => new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))))
  return s
}

function seritGeometrisi(seritler) {
  const konum = seritler.flatMap((s) => seritUcgenleri(s.noktalar, s.genislik))
  if (!konum.length) return null
  const g = new THREE.BufferGeometry()
  const v = new Float32Array((konum.length / 2) * 3)
  for (let i = 0, j = 0; i < konum.length; i += 2, j += 3) { v[j] = konum[i]; v[j + 1] = konum[i + 1] }
  g.setAttribute('position', new THREE.BufferAttribute(v, 3))
  g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(v.length).map((_, i) => (i % 3 === 2 ? 1 : 0)), 3))
  return g
}

// Alan içinde (delikler hariç) sözde-rastgele ağaç noktaları; disla: bina çevresi daireleri (dünya x, z)
function alandaAgaclar(alan, adet, disla, tohum) {
  const dunya = alan.map((h) => h.map(([x, y]) => [x, -y]))
  const xs = dunya[0].map((p) => p[0]), zs = dunya[0].map((p) => p[1])
  const [minX, maxX, minZ, maxZ] = [Math.min(...xs), Math.max(...xs), Math.min(...zs), Math.max(...zs)]
  const rnd = sozdeRastgele(tohum)
  const sonuc = []
  for (let d = 0; d < adet * 20 && sonuc.length < adet; d++) {
    const x = minX + rnd() * (maxX - minX), z = minZ + rnd() * (maxZ - minZ)
    if (!noktaIcinde([x, z], dunya[0]) || dunya.slice(1).some((h) => noktaIcinde([x, z], h))) continue
    if (disla.some((b) => Math.hypot(x - b.x, z - b.y) < b.r)) continue
    sonuc.push({ x, y: z, olcek: 0.75 + rnd() * 0.7, donus: rnd() * Math.PI * 2 })
  }
  return sonuc
}

function Katman({ sinif, katman, sira, gece }) {
  const [alanG, seritG] = useMemo(() => [
    katman.alanlar.length ? new THREE.ShapeGeometry(katman.alanlar.map(sekil)) : null,
    seritGeometrisi(katman.seritler),
  ], [katman])
  useEffect(() => () => { alanG?.dispose(); seritG?.dispose() }, [alanG, seritG])
  const renk = ZEMIN_3B[sinif][gece ? 1 : 0]
  const malzeme = <meshStandardMaterial color={renk} roughness={1} depthWrite={false} />
  return (
    <>
      {[alanG, seritG].filter(Boolean).map((g, i) => (
        <mesh key={i} geometry={g} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.05, 0]} renderOrder={sira}
          receiveShadow raycast={() => null}>
          {malzeme}
        </mesh>
      ))}
    </>
  )
}

// kutu: zemin verisinin kapsadığı dikdörtgen (yerel metre {minX, maxX, minY, maxY}); sinirYerel: sınır halkaları
export default function Zemin({ katmanlar, siniflar, kutu, sinirYerel, disla, gece }) {
  const ortu = useMemo(() => {
    if (!sinirYerel.length || !kutu) return null
    const { minX, maxX, minY, maxY } = kutu
    const s = new THREE.Shape([new THREE.Vector2(minX, minY), new THREE.Vector2(maxX, minY),
      new THREE.Vector2(maxX, maxY), new THREE.Vector2(minX, maxY)])
    s.holes = sinirYerel.map((h) => new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))))
    return new THREE.ShapeGeometry(s)
  }, [kutu, sinirYerel])
  const tabanG = useMemo(() => {
    if (!kutu) return null
    const { minX, maxX, minY, maxY } = kutu
    const g = new THREE.PlaneGeometry(maxX - minX, maxY - minY)
    g.translate((minX + maxX) / 2, (minY + maxY) / 2, 0)
    return g
  }, [kutu])
  useEffect(() => () => { ortu?.dispose(); tabanG?.dispose() }, [ortu, tabanG])

  const agaclar = useMemo(() => {
    const dagilim = agacDagilimi(katmanlar)
    return Object.entries(dagilim).flatMap(([sinif, liste]) =>
      liste.flatMap(([i, adet]) => alandaAgaclar(katmanlar[sinif].alanlar[i], adet, disla, 7919 * (i + 1) + sinif.length)))
  }, [katmanlar, disla])

  const disari = ZEMIN_3B.disarisi[gece ? 1 : 0]
  return (
    <>
      {/* sınır dışındaki taban (sınır içi taban Cevre'nin SinirZemini'dir, onun biraz altında) */}
      {tabanG && (
        <mesh geometry={tabanG} rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.2, 0]} receiveShadow raycast={() => null}
          renderOrder={-2}>
          <meshStandardMaterial color={disari} roughness={1} depthWrite={false} />
        </mesh>
      )}
      {siniflar.map((s, i) => katmanlar[s] && <Katman key={s} sinif={s} katman={katmanlar[s]} sira={i + 1} gece={gece} />)}
      {ortu && (
        <mesh geometry={ortu} rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.1, 0]} renderOrder={siniflar.length + 1}
          raycast={() => null}>
          <meshBasicMaterial color={disari} transparent opacity={DISARI_ORTU_OPAKLIK} depthWrite={false} />
        </mesh>
      )}
      <Agaclar noktalar={agaclar} gece={gece} />
    </>
  )
}

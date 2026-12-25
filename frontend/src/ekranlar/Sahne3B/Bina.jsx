import { useMemo, useRef, useLayoutEffect } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import { kodHash, sinirKutusu } from './geo3d.js'
import { catiRengiCinsi } from '../../alan/sahne3b.js'
import { DURUM_KARISIM, DURUM_RENK_3B, SAHNE_3B } from '../../tasarim/renkler.js'

const DURUM_HALKA = { ayakta: '#4FAE6C', kismi: '#E08E2E', cevrimdisi: '#D1453B', yedekte: '#4FAE6C' }
const CAM_RENK = '#9FC3D9'
// Çatılar koyu gri (14 Aralık, Seviye 1): krem cepheyle karşıtlık, kuş bakışında şekli okutur
// Çatı rengi bina türüne göre (alan/sahne3b.js: catiRengiCinsi; görsel tercih): kiremit ya da gri
const DUZ_CATI_RENK = SAHNE_3B.cati.gunduz
const catiRengi = (veri) => (catiRengiCinsi(veri.tur) === 'kiremit' ? SAHNE_3B.kiremit : DUZ_CATI_RENK)
const PARAPET_RENK = '#646A72'
const TONOZ_RENK = '#6E7780'

/** Cephe rengi: krem taban; kapsamdaki binada durum rengi DURUM_KARISIM oranında karışır, kapsam dışında soluk krem. */
export function cepheRengi(veri) {
  if (veri.kapsamda === false) return SAHNE_3B.kapsamDisiDuvar.gunduz
  const c = new THREE.Color(veri.cepheStili.duvar)
  c.lerp(new THREE.Color(DURUM_RENK_3B[veri.durum] ?? DURUM_RENK_3B.ayakta), DURUM_KARISIM)
  return `#${c.getHexString()}`
}

function parcaShape(p) {
  return new THREE.Shape(p.disYerel.map(([x, y]) => new THREE.Vector2(x, y)))
}

// Tek bir opak/cam parçayı (kanat, kule, kademeli blok, cam bağlantı) çizer
function Parca({ p, duvarRenk, renkBindirme }) {
  const geometry = useMemo(() => new THREE.ExtrudeGeometry(parcaShape(p), { depth: p.yukseklik, bevelEnabled: false, steps: 1 }), [p])
  const matRef = useRef()
  const ilk = useRef(false)
  const hedef = useMemo(() => new THREE.Color(renkBindirme || duvarRenk), [renkBindirme, duvarRenk])
  useLayoutEffect(() => {
    if (matRef.current && !ilk.current) { matRef.current.color.copy(hedef); ilk.current = true }
  }, [hedef])
  useFrame(() => { if (matRef.current && !p.cam) matRef.current.color.lerp(hedef, 0.08) })

  if (p.cam) {
    return (
      <mesh geometry={geometry} rotation={[-Math.PI / 2, 0, 0]} castShadow receiveShadow>
        <meshPhysicalMaterial color={CAM_RENK} transparent opacity={0.55} roughness={0.15} metalness={0.1} />
      </mesh>
    )
  }
  return (
    <mesh geometry={geometry} rotation={[-Math.PI / 2, 0, 0]} castShadow receiveShadow>
      <meshStandardMaterial ref={matRef} roughness={0.85} metalness={0.02} />
    </mesh>
  )
}

// Bir kanadın (basit dikdörtgen parça) kırma çatısı: KENDİ BufferGeometry'si ile üretilir.
// Köşeler saçak seviyesinde (0.5 m taşmalı), 2 mahya noktası (w==d ise tek tepe/piramit).
// Uzun kenarlarda 2 yamuk, kısa kenarlarda 2 üçgen yüz — hepsi aynı grupta, ayrı dönüş/ölçek yok.
function canatCatisiGeometrisi(w, d, rh) {
  const hw = w / 2, hd = d / 2
  const hwE = hw + 0.5, hdE = hd + 0.5 // saçak taşması
  const ridgeA = Math.max(0, hw - hd) // w>=d varsayımıyla çağrılır

  const ePP = [hwE, 0, hdE], ePM = [hwE, 0, -hdE], eMM = [-hwE, 0, -hdE], eMP = [-hwE, 0, hdE]
  const rP = [ridgeA, rh, 0], rM = [-ridgeA, rh, 0]

  const ucgenler = [
    // +d tarafı (uzun kenar yamuğu, w==d ise üçgene dejenere olur)
    [eMP, ePP, rP], [eMP, rP, rM],
    // -d tarafı
    [ePM, eMM, rM], [ePM, rM, rP],
    // kısa kenar uçları (üçgen)
    [ePP, ePM, rP],
    [eMM, eMP, rM],
  ]
  const pos = new Float32Array(ucgenler.flat().flat())
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  geo.computeVertexNormals()
  return geo
}

// Sınır kutusunu doldurmayan parçanın (döndürülmüş, L, ince uzun OSM şekli) çatısı: şeklin kendisi, ince ve düz.
// Kutuya göre kurulan kiremit/düz çatı bu parçalarda binadan taşıyordu (B55 kahverengi eşkenar dörtgen, TEK).
function SekilCatisi({ p, renk }) {
  const geometry = useMemo(() => new THREE.ExtrudeGeometry(parcaShape(p), { depth: 0.4, bevelEnabled: false, steps: 1 }), [p])
  return (
    <mesh geometry={geometry} rotation={[-Math.PI / 2, 0, 0]} position={[0, p.yukseklik, 0]} castShadow receiveShadow>
      <meshStandardMaterial color={renk} roughness={0.9} />
    </mesh>
  )
}

// Opak bir kanadın üstüne, türüne göre çatı (kiremit/tonoz/düz+parapet) ve küçük teknik
// üniteler ekler. HER KANAT kendi çatısını alır (L/U/avlu'da artık her parça basit bir
// dikdörtgen olduğu için bu otomatik olarak doğru çalışır).
function Cati({ p, cins, kod, veriMerkezi, renk }) {
  const sinir = useMemo(() => sinirKutusu(p.disYerel), [p])
  const genislik = sinir.maxX - sinir.minX
  const derinlik = sinir.maxY - sinir.minY
  const mx = (sinir.minX + sinir.maxX) / 2
  const mz = -(sinir.minY + sinir.maxY) / 2
  const h = kodHash(kod + p.yukseklik)
  const buyukMu = genislik * derinlik > 2200
  const w = Math.max(genislik, derinlik), d = Math.min(genislik, derinlik)
  const rh = Math.max(2.4, Math.min(30, d * 0.35))
  // Hooks her zaman aynı sırada çağrılmalı — bu yüzden koşula girmeden ÖNCE çağrılıyor
  const kiremitGeo = useMemo(() => canatCatisiGeometrisi(w, d, rh), [w, d, rh])

  if (cins === 'kiremit') {
    const geometry = kiremitGeo
    return (
      <group position={[mx, p.yukseklik, mz]} rotation={[0, genislik >= derinlik ? 0 : Math.PI / 2, 0]}>
        <mesh geometry={geometry} castShadow>
          <meshStandardMaterial color={renk} roughness={0.8} side={THREE.DoubleSide} />
        </mesh>
      </group>
    )
  }
  if (cins === 'tonoz') {
    const boyUzunMu = genislik >= derinlik
    const uzunKenar = Math.max(genislik, derinlik) * 1.02
    const kisaKenar = Math.min(genislik, derinlik)
    return (
      <group position={[mx, p.yukseklik, mz]} rotation={[0, boyUzunMu ? Math.PI / 2 : 0, 0]}>
        <mesh rotation={[0, 0, Math.PI / 2]} castShadow>
          <cylinderGeometry args={[kisaKenar / 2, kisaKenar / 2, uzunKenar, 16, 1, false, 0, Math.PI]} />
          <meshStandardMaterial color={TONOZ_RENK} roughness={0.5} metalness={0.3} side={THREE.DoubleSide} />
        </mesh>
      </group>
    )
  }
  // düz çatı: ince plaka + parapet (kenar duvarcığı) + (veri merkezinde soğutma üniteleri, büyük
  // binalarda birkaç teknik kutu)
  const uniteler = []
  if (veriMerkezi) {
    uniteler.push([-genislik * 0.22, 0], [genislik * 0.22, 0])
  } else if (buyukMu) {
    const adet = 1 + (h % 2)
    for (let i = 0; i < adet; i++) uniteler.push([((h >> (i + 2)) % 7 - 3) * genislik * 0.09, ((h >> (i + 4)) % 5 - 2) * derinlik * 0.09])
  }
  const parapetKalinlik = 0.35
  return (
    <group position={[mx, p.yukseklik, mz]}>
      <mesh castShadow receiveShadow>
        <boxGeometry args={[genislik * 1.01, 0.4, derinlik * 1.01]} />
        <meshStandardMaterial color={renk} roughness={0.9} />
      </mesh>
      {/* parapet: çatı kenarını çevreleyen alçak duvarcık, "düz gri levha" izlenimini kırar */}
      <mesh position={[0, 0.55, derinlik / 2 - parapetKalinlik / 2]} castShadow>
        <boxGeometry args={[genislik * 1.01, 0.9, parapetKalinlik]} />
        <meshStandardMaterial color={PARAPET_RENK} roughness={0.85} />
      </mesh>
      <mesh position={[0, 0.55, -(derinlik / 2 - parapetKalinlik / 2)]} castShadow>
        <boxGeometry args={[genislik * 1.01, 0.9, parapetKalinlik]} />
        <meshStandardMaterial color={PARAPET_RENK} roughness={0.85} />
      </mesh>
      <mesh position={[genislik / 2 - parapetKalinlik / 2, 0.55, 0]} castShadow>
        <boxGeometry args={[parapetKalinlik, 0.9, derinlik * 1.01]} />
        <meshStandardMaterial color={PARAPET_RENK} roughness={0.85} />
      </mesh>
      <mesh position={[-(genislik / 2 - parapetKalinlik / 2), 0.55, 0]} castShadow>
        <boxGeometry args={[parapetKalinlik, 0.9, derinlik * 1.01]} />
        <meshStandardMaterial color={PARAPET_RENK} roughness={0.85} />
      </mesh>
      {uniteler.map(([ox, oz], i) => (
        <mesh key={i} position={[ox, 0.9, oz]} castShadow>
          <boxGeometry args={[1.8, 1.2, 1.8]} />
          <meshStandardMaterial color="#B9BEC2" roughness={0.7} metalness={0.2} />
        </mesh>
      ))}
    </group>
  )
}

// Ana girişte ince saçak + iki ince direk (en büyük kanadın en uzun kenarının orta noktasında)
function GirisSacagi({ anaParca }) {
  const bilgi = useMemo(() => {
    const pts = anaParca.disYerel
    let enUzun = null, enUzunBoy = 0
    for (let i = 0; i < pts.length; i++) {
      const [x0, y0] = pts[i], [x1, y1] = pts[(i + 1) % pts.length]
      const boy = Math.hypot(x1 - x0, y1 - y0)
      if (boy > enUzunBoy) { enUzunBoy = boy; enUzun = [x0, y0, x1, y1] }
    }
    const [x0, y0, x1, y1] = enUzun
    const dx = x1 - x0, dy = y1 - y0, boy = Math.hypot(dx, dy)
    const ndx = dy / boy, ndy = -dx / boy
    const mx = (x0 + x1) / 2, my = (y0 + y1) / 2
    return { pos: [mx + ndx * 0.6, -(my + ndy * 0.6)], rotY: Math.atan2(ndx, -ndy) }
  }, [anaParca])

  return (
    <group position={[bilgi.pos[0], 0, bilgi.pos[1]]} rotation={[0, bilgi.rotY, 0]}>
      <mesh position={[0, 2.6, 0.5]} castShadow>
        <boxGeometry args={[3.2, 0.15, 1.1]} />
        <meshStandardMaterial color="#8A8F94" roughness={0.6} metalness={0.3} />
      </mesh>
      <mesh position={[-1.3, 1.25, 0.9]}><cylinderGeometry args={[0.08, 0.08, 2.5, 6]} /><meshStandardMaterial color="#8A8F94" /></mesh>
      <mesh position={[1.3, 1.25, 0.9]}><cylinderGeometry args={[0.08, 0.08, 2.5, 6]} /><meshStandardMaterial color="#8A8F94" /></mesh>
    </group>
  )
}

export default function Bina({ veri, secili, hoverli, gece, onClick, onDoubleClick, onHoverDegis }) {
  const ringRef = useRef()
  useFrame(({ clock }) => {
    if (ringRef.current && veri.durum === 'cevrimdisi') {
      const nabiz = 0.45 + 0.35 * Math.sin(clock.elapsedTime * 3)
      ringRef.current.material.opacity = nabiz
    }
  })

  const anaParca = veri.parcalar.reduce((a, b) => (a.alan >= b.alan ? a : b))
  const govde = veri.govde
  const ringYaricap = Math.max(govde.genislik, govde.derinlik) / 2 + 2.2

  return (
    <group>
      {veri.parcalar.map((p, i) => (
        <group key={i} onClick={(e) => { e.stopPropagation(); onClick(e) }}
          onDoubleClick={(e) => { e.stopPropagation(); onDoubleClick?.(e) }}
          onPointerOver={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
          onPointerMove={(e) => { e.stopPropagation(); onHoverDegis(e, true) }}
          onPointerOut={(e) => { e.stopPropagation(); onHoverDegis(e, false) }}>
          <Parca p={p} duvarRenk={cepheRengi(veri)}
            renkBindirme={hoverli ? '#DCE6FF' : secili ? '#E7E2F5' : null} />
          {!p.cam && (p.cati === 'sekil' ? <SekilCatisi p={p} renk={catiRengi(veri)} />
            : <Cati p={p} cins={p.cati} kod={veri.kod} veriMerkezi={veri.veriMerkezi} renk={catiRengi(veri)} />)}
        </group>
      ))}

      {/* Kapsam dışı bina (ADR-035): giriş saçağı ve durum halkası yok (ağı yok; ≈300 binada da hafif kalsın) */}
      {veri.kapsamda !== false && <GirisSacagi anaParca={anaParca} />}

      {veri.kapsamda !== false && <mesh ref={ringRef} position={[govde.merkez[0], 0.08, govde.merkez[1]]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[ringYaricap * 0.88, ringYaricap, 48]} />
        <meshBasicMaterial color={DURUM_HALKA[veri.durum]} transparent opacity={0.6} side={THREE.DoubleSide} depthWrite={false} />
      </mesh>}

      {veri.omurgaRenk && (
        <mesh position={[govde.merkez[0], veri.yukseklikUst + 0.6, govde.merkez[1]]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[2.8, 3.6, 32]} />
          <meshBasicMaterial color={veri.omurgaRenk} transparent opacity={gece ? 0.85 : 0.5} depthWrite={false} />
        </mesh>
      )}
    </group>
  )
}

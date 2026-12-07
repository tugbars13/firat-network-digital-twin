import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, Billboard } from '@react-three/drei'
import * as THREE from 'three'

// Perspektifte görünen boyut ∝ (otantik_boy / REF) — mesafeden TAMAMEN bağımsız bir sabittir
// (bkz. dosya sonu: ~950px yükseklikte, 38° FOV'da ~16px yazı boyu hedefiyle kalibre edildi).
const REF_MESAFE = 480
const DUSEY_ARALIK_PX = 24 // üst üste binen etiketler bu kadar piksel ayrılır

// Bütün bina etiketlerini TEK yerde yönetir: mesafeden bağımsız sabit ekran boyutu + ekranda
// üst üste binen etiketleri dikey olarak ayırma (greedy, ekran-Y'ye göre sıralı yerleştirme).
export default function Etiketler({ liste }) {
  const grupRefs = useRef([])
  const kaydirmaRefs = useRef([])
  const vecs = useMemo(() => liste.map((l) => new THREE.Vector3(...l.pos)), [liste])

  useFrame(({ camera, size }) => {
    const fovRad = (camera.fov * Math.PI) / 180
    const pxBirimBasi = size.height / (2 * Math.tan(fovRad / 2)) / REF_MESAFE // 1 yerel birim kaç piksel
    const yerBirimBasiPx = pxBirimBasi > 0 ? 1 / pxBirimBasi : 0

    const ekranlar = []
    liste.forEach((l, i) => {
      const grup = grupRefs.current[i]
      if (!grup) return
      const d = camera.position.distanceTo(vecs[i])
      const s = Math.max(0.35, d / REF_MESAFE)
      grup.scale.setScalar(s)
      const proj = vecs[i].clone().project(camera)
      if (proj.z > 1) return // kamera arkasında
      ekranlar.push({
        i, x: (proj.x * 0.5 + 0.5) * size.width, y: (-proj.y * 0.5 + 0.5) * size.height,
        genislikPx: Math.max(34, l.kod.length * 7 + 18),
      })
    })

    // Ekran-Y'ye göre sırala, yatayda yakın olup çakışanları aşağı kaydır (greedy yığma)
    ekranlar.sort((a, b) => a.y - b.y)
    const yerlesenler = []
    ekranlar.forEach((e) => {
      let kaymaPx = 0
      yerlesenler.forEach((y) => {
        const dx = Math.abs(e.x - y.x)
        if (dx < (e.genislikPx + y.genislikPx) / 2) {
          const gereken = y.yYerlesik + DUSEY_ARALIK_PX - e.y
          if (gereken > kaymaPx) kaymaPx = gereken
        }
      })
      e.yYerlesik = e.y + kaymaPx
      yerlesenler.push(e)
      const kaydirma = kaydirmaRefs.current[e.i]
      if (kaydirma) kaydirma.position.y = -kaymaPx * yerBirimBasiPx // ekranda aşağı = yerelde -Y yönü
    })
  })

  return (
    <>
      {liste.map((l, i) => (
        <group key={l.kod} ref={(el) => (grupRefs.current[i] = el)} position={l.pos}>
          <Billboard>
            <group ref={(el) => (kaydirmaRefs.current[i] = el)}>
              <mesh position={[0, 0, -0.05]} renderOrder={9999}>
                <planeGeometry args={[Math.max(13, l.kod.length * 5.2), 8]} />
                <meshBasicMaterial color="#ffffff" transparent opacity={0.94} depthTest={false} depthWrite={false} fog={false} />
              </mesh>
              {/* Yazının malzemesi de derinlik testsiz (depthTest=false), kutuyla aynı: eskiden kutu her şeyin
                  üstünde çiziliyor ama yazı derinliğe uyuyordu; yoğun bölgede aşağı kaydırılan etiketin yazısı başka
                  binanın arkasında kalınca kutu boş görünüyordu (P1 öncesinden kalan hata, 7 Aralık). */}
              <Text fontSize={6.2} color={l.renk} anchorX="center" anchorY="middle"
                outlineWidth={0.05} outlineColor="#ffffff" renderOrder={10000}>
                {l.kod}
                <meshBasicMaterial attach="material" depthTest={false} depthWrite={false} fog={false} toneMapped={false} />
              </Text>
            </group>
          </Billboard>
        </group>
      ))}
    </>
  )
}

// Kalibrasyon notu: REF_MESAFE = otantik_fontSize(6.2) * viewport_h(~950) / (hedef_px(16) * 2*tan(FOV/2))
// 38° FOV -> yarım=19°, tan(19°)=0.3443  =>  REF ≈ 6.2*950/(16*2*0.3443) ≈ 507 (480 ile aynı mertebede)

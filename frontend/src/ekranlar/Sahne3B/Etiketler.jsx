import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, Billboard } from '@react-three/drei'
import * as THREE from 'three'
import { gorunurEtiketler } from '../../alan/sahne3b.js'
import YAZI_TIPI from '../../tasarim/yazi/inter-500.woff?url'   // Türkçe harfler tam, internetsiz (docs/araclar/yazi_tipi_birlestir.py)

// Perspektifte görünen boyut ∝ (otantik_boy / REF) — mesafeden TAMAMEN bağımsız bir sabittir
// (bkz. dosya sonu: ~950px yükseklikte, 38° FOV'da ~16px yazı boyu hedefiyle kalibre edildi).
const REF_MESAFE = 480
const KUTU_YUKSEKLIK = 8
// Kısa adlarda büyük harf payı daha çok ("FÜBAP": 5,2 birim/harf); uzun adlarda küçük harfler daha dar (3,6)
const kutuGenislik = (metin) => Math.max(13, metin.length > 10 ? metin.length * 3.6 : metin.length * 5.2)

// Bütün bina etiketlerini TEK yerde yönetir: mesafeden bağımsız sabit ekran boyutu. Etiket hep kendi binasının
// üstünde durur; ekranda çakışan etiket itilmez (eskiden sütun sütun aşağı itiliyordu ve hangi binaya ait olduğu
// kayboluyordu), gizlenir. Hangisinin görüneceği alan/sahne3b.js: gorunurEtiketler (seçili/üzerine gelinen her
// zaman; sonra yakın olan). Adsız yapının etiketi yoktur: listeye hiç girmez (alan/bina_adi.js).
// vurgulu: [seçili kod, üzerine gelinen kod] (null olabilir)
// onGorunurDegis(kodlar): görünen etiket kümesi DEĞİŞİNCE çağrılır (her karede değil); sahne bunu kabın
// data-gorunur-etiketler niteliğine yazar, Playwright oradan okur (canvas içi DOM'da görünmez).
export default function Etiketler({ liste, vurgulu = [], onGorunurDegis }) {
  const grupRefs = useRef([])
  const sonAnahtar = useRef('')
  const vecs = useMemo(() => liste.map((l) => new THREE.Vector3(...l.pos)), [liste])

  useFrame(({ camera, size }) => {
    const fovRad = (camera.fov * Math.PI) / 180
    const pxBirimBasi = size.height / (2 * Math.tan(fovRad / 2)) / REF_MESAFE // 1 yerel birim kaç piksel

    const adaylar = []
    liste.forEach((l, i) => {
      const grup = grupRefs.current[i]
      if (!grup) return
      const d = camera.position.distanceTo(vecs[i])
      const s = Math.max(0.35, d / REF_MESAFE)
      grup.scale.setScalar(s)
      const proj = vecs[i].clone().project(camera)
      if (proj.z > 1 || Math.abs(proj.x) > 1.1 || Math.abs(proj.y) > 1.1) { grup.visible = false; return } // ekran dışı
      const oran = (s * REF_MESAFE) / d // yakında küçülme sınırı (0.35) etkisi
      adaylar.push({
        kod: l.kod, i, mesafe: d, vurgulu: vurgulu.includes(l.kod),
        x: (proj.x * 0.5 + 0.5) * size.width, y: (-proj.y * 0.5 + 0.5) * size.height,
        genislik: kutuGenislik(l.metin) * pxBirimBasi * oran, yukseklik: KUTU_YUKSEKLIK * pxBirimBasi * oran,
      })
    })
    const gorunur = gorunurEtiketler(adaylar)
    adaylar.forEach((e) => { grupRefs.current[e.i].visible = gorunur.has(e.kod) })
    const anahtar = [...gorunur].sort().join(',')
    if (anahtar !== sonAnahtar.current) { sonAnahtar.current = anahtar; onGorunurDegis?.(anahtar) }
  })

  return (
    <>
      {liste.map((l, i) => (
        <group key={l.kod} ref={(el) => (grupRefs.current[i] = el)} position={l.pos}>
          <Billboard>
            <group>
              <mesh position={[0, 0, -0.05]} renderOrder={9999}>
                <planeGeometry args={[kutuGenislik(l.metin), KUTU_YUKSEKLIK]} />
                <meshBasicMaterial color="#ffffff" transparent opacity={0.94} depthTest={false} depthWrite={false} fog={false} />
              </mesh>
              {/* Yazının malzemesi de derinlik testsiz (depthTest=false), kutuyla aynı: eskiden kutu her şeyin
                  üstünde çiziliyor ama yazı derinliğe uyuyordu; yoğun bölgede aşağı kaydırılan etiketin yazısı başka
                  binanın arkasında kalınca kutu boş görünüyordu (P1 öncesinden kalan hata, 7 Aralık; 13 Aralık'tan beri itme yok). */}
              <Text font={YAZI_TIPI} fontSize={6.2} color={l.renk} anchorX="center" anchorY="middle"
                outlineWidth={0.05} outlineColor="#ffffff" renderOrder={10000}>
                {l.metin}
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

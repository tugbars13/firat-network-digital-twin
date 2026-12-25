import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Text, Billboard } from '@react-three/drei'
import * as THREE from 'three'
import { IKINCIL_BOY, IKINCIL_OPAKLIK, IKINCIL_UZAKLIK_3B, etiketYerlesimi } from '../../alan/etiket_yerlesimi.js'
import { SAHNE_3B } from '../../tasarim/renkler.js'
import YAZI_TIPI from '../../tasarim/yazi/inter-500.woff?url'   // Türkçe harfler tam, internetsiz (docs/araclar/yazi_tipi_birlestir.py)

// Perspektifte görünen boyut ∝ (otantik_boy / REF) — mesafeden TAMAMEN bağımsız bir sabittir
// (bkz. dosya sonu: ~950px yükseklikte, 38° FOV'da ~16px yazı boyu hedefiyle kalibre edildi).
const REF_MESAFE = 480
const KUTU_YUKSEKLIK = 8
// Kısa adlarda büyük harf payı daha çok ("FÜBAP": 5,2 birim/harf); uzun adlarda küçük harfler daha dar (3,6)
const kutuGenislik = (metin) => Math.max(13, metin.length > 10 ? metin.length * 3.6 : metin.length * 5.2)

// Bütün bina etiketlerini TEK yerde yönetir: mesafeden bağımsız sabit ekran boyutu. Yerleşim kuralı alan/etiket_yerlesimi.js
// (2B ile ortak): akademik/idari ve kritik binanın adı her zaman görünür, çakışırsa yukarı kayar, ince çizgiyle binasına bağlı
// kalır; sosyal, teknik ve ağ dışı binalar yakınlaşınca küçük ve soluk. Adsız yapının etiketi yoktur: listeye hiç girmez (alan/bina_adi.js).
// vurgulu: [seçili kod, üzerine gelinen kod] (null olabilir)
// onGorunurDegis(kodlar): görünen etiket kümesi DEĞİŞİNCE çağrılır (her karede değil); sahne bunu kabın
// data-gorunur-etiketler niteliğine yazar, Playwright oradan okur (canvas içi DOM'da görünmez).
export default function Etiketler({ liste, vurgulu = [], gece = false, onGorunurDegis }) {
  const renkler = SAHNE_3B.etiket[gece ? 'gece' : 'gunduz']
  // Omurga binasının rengi koyu zeminde okunmaz: gece açılır
  const yaziRengi = (renk) => (!renk ? renkler.yazi : gece ? `#${new THREE.Color(renk).lerp(new THREE.Color('#FFFFFF'), 0.45).getHexString()}` : renk)
  const grupRefs = useRef([])
  const kayanRefs = useRef([])      // etiketin kutusu + yazısı; çakışınca binanın üstünde yukarı kayar
  const cizgiRefs = useRef([])      // kayan etiketi binasına bağlayan ince çizgi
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
      const one = vurgulu.includes(l.kod)
      if (l.ikincil && !one && d > IKINCIL_UZAKLIK_3B) { grup.visible = false; return }
      const s = Math.max(0.35, d / REF_MESAFE) * (l.ikincil && !one ? IKINCIL_BOY : 1)
      grup.scale.setScalar(s)
      const proj = vecs[i].clone().project(camera)
      if (proj.z > 1 || Math.abs(proj.x) > 1.1 || Math.abs(proj.y) > 1.1) { grup.visible = false; return } // ekran dışı
      const oran = (s * REF_MESAFE) / d // yakında küçülme sınırı (0.35) etkisi
      adaylar.push({
        kod: l.kod, i, mesafe: d, vurgulu: one, ikincil: l.ikincil, birimPx: pxBirimBasi * oran,
        x: (proj.x * 0.5 + 0.5) * size.width, y: (-proj.y * 0.5 + 0.5) * size.height,
        genislik: kutuGenislik(l.metin) * pxBirimBasi * oran, yukseklik: KUTU_YUKSEKLIK * pxBirimBasi * oran,
      })
    })
    const yerlesim = etiketYerlesimi(adaylar, { genislik: size.width, yukseklik: size.height })
    adaylar.forEach((e) => {
      const grup = grupRefs.current[e.i], kayan = kayanRefs.current[e.i], cizgi = cizgiRefs.current[e.i]
      const yeni = yerlesim.has(e.kod)
      if (yeni) {
        const { x, y } = yerlesim.get(e.kod)
        const hedef = y / e.birimPx
        kayan.position.x = x / e.birimPx                 // kenardan taşmasın; hemen uygulanır ki kaydırırken kesilmesin
        // Yeni görünen doğrudan yerine; görünen yumuşak kayar (kamera dönerken zıplamasın)
        kayan.position.y = grup.visible ? kayan.position.y + (hedef - kayan.position.y) * 0.25 : hedef
        const boy = kayan.position.y - KUTU_YUKSEKLIK / 2
        cizgi.visible = boy > 1
        cizgi.scale.y = Math.max(boy, 0.01)
        cizgi.position.y = boy / 2
      }
      grup.visible = yeni
    })
    const anahtar = [...yerlesim.keys()].sort().join(',')
    if (anahtar !== sonAnahtar.current) { sonAnahtar.current = anahtar; onGorunurDegis?.(anahtar) }
  })

  return (
    <>
      {liste.map((l, i) => (
        <group key={l.kod} ref={(el) => (grupRefs.current[i] = el)} position={l.pos}>
          <Billboard>
            <mesh ref={(el) => (cizgiRefs.current[i] = el)} renderOrder={9998} visible={false}>
              <planeGeometry args={[0.5, 1]} />
              <meshBasicMaterial color={renkler.yazi} transparent opacity={0.55} depthTest={false} depthWrite={false} fog={false} toneMapped={false} />
            </mesh>
            <group ref={(el) => (kayanRefs.current[i] = el)}>
              <mesh position={[0, 0, -0.05]} renderOrder={9999}>
                <planeGeometry args={[kutuGenislik(l.metin), KUTU_YUKSEKLIK]} />
                <meshBasicMaterial color={renkler.kutu} transparent opacity={l.ikincil && !vurgulu.includes(l.kod) ? IKINCIL_OPAKLIK * 0.8 : 0.88} depthTest={false} depthWrite={false} fog={false} />
              </mesh>
              {/* Yazının malzemesi de derinlik testsiz (depthTest=false), kutuyla aynı: eskiden kutu her şeyin
                  üstünde çiziliyor ama yazı derinliğe uyuyordu; yoğun bölgede aşağı kaydırılan etiketin yazısı başka
                  binanın arkasında kalınca kutu boş görünüyordu (P1 öncesinden kalan hata, 7 Aralık; 13 Aralık'tan beri itme yok). */}
              <Text font={YAZI_TIPI} fontSize={6.2} color={yaziRengi(l.renk)} anchorX="center" anchorY="middle"
                outlineWidth={0.05} outlineColor={renkler.kutu} renderOrder={10000}>
                {l.metin}
                <meshBasicMaterial attach="material" depthTest={false} depthWrite={false} fog={false} toneMapped={false} transparent opacity={l.ikincil && !vurgulu.includes(l.kod) ? IKINCIL_OPAKLIK : 1} />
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

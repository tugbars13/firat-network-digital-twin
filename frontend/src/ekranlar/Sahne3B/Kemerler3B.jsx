// 3B ışık kemerleri ve fiziksel güzergâh (ADR-042). Geometri alan/kemer.js ve alan/kablo_yolu.js'te, sabitler
// alan/kablo_renkleri.js'te; burada yalnız three.js'e çevrilir.
//
// Kemer tek bir şerittir ve küçük bir gölgelendiriciyle (shader) çizilir: çizgi, parlama, kesik ve akan ışıklar aynı çizim
// çağrısında. Neden hazır çizgi (Line2) değil? Parlama için üst üste 2-3 çizgi gerekiyordu ve saydam parçaların ek yerleri nokta
// nokta parlıyordu. Kalınlık pikseldir: köşe, bakış uzayında kameraya dik yönde "istenen piksel × o uzaklıkta bir pikselin
// metresi" kadar kaydırılır. Gece toplamalı karışım (ışık gibi üst üste eklenir), gündüz normal karışım (açık zeminde ışık görünmez).
import { useEffect, useMemo } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import { Billboard, Line, Text } from '@react-three/drei'
import * as THREE from 'three'
import { KABLO_KENARI, KEMER, ORTAK_KANAL_RENGI, hatKalinligi, hatOpakligi, hatRengi } from '../../alan/kablo_renkleri.js'
import { birikimliUzunluk, sikla, yolNoktasi } from '../../alan/kablo_yolu.js'
import { seritVerisi } from '../../alan/kemer.js'
import { useAzHareket } from '../../durum/azHareket.js'
import YAZI_TIPI from '../../tasarim/yazi/inter-500.woff?url'

const KOSE = /* glsl */ `
  attribute vec3 yon; attribute float kenar; attribute float uzaklik;
  uniform float yariPx, pikselOrani;
  varying float vKenar, vUzaklik, vMetrePx;
  void main() {
    vec4 p = modelViewMatrix * vec4(position, 1.0);
    vec3 t = (modelViewMatrix * vec4(yon, 0.0)).xyz;
    vMetrePx = max(-p.z, 0.5) * pikselOrani;
    vec3 yan = cross(t, p.xyz);
    p.xyz += normalize(yan + vec3(1e-6)) * kenar * yariPx * vMetrePx;
    vKenar = kenar; vUzaklik = uzaklik;
    gl_Position = projectionMatrix * p;
  }`
const PARCA = /* glsl */ `
  uniform vec3 renk; uniform float opaklik, yariPx, kalinPx, haleGucu, kesik, bosluk, zaman, aralik, hiz, akisGucu;
  varying float vKenar, vUzaklik, vMetrePx;
  void main() {
    float d = abs(vKenar) * yariPx;
    float cizgi = 1.0 - smoothstep(kalinPx * 0.5 - 0.6, kalinPx * 0.5 + 0.6, d);
    float h = d / (yariPx * 0.5);
    float a = cizgi + haleGucu * exp(-h * h) * (1.0 - vKenar * vKenar);
    if (kesik > 0.0) {
      float m = mod(vUzaklik, kesik + bosluk), y = vMetrePx;
      a *= smoothstep(0.0, y, m) * (1.0 - smoothstep(kesik, kesik + y, m));
    }
    vec3 c = renk;
    if (akisGucu > 0.0) {
      float s = (fract((vUzaklik - zaman * hiz) / aralik) - 0.5) * aralik / vMetrePx;
      float isik = akisGucu * exp(-(s * s + d * d) / 7.0);
      a += isik; c = mix(c, vec3(1.0), clamp(isik, 0.0, 1.0));
    }
    a = min(a, 1.5) * opaklik;
    if (a < 0.004) discard;
    gl_FragColor = vec4(c, min(a, 1.0));
  }`

// Çizim sırası: dikkat çekmesi gereken üstte
const SIRA = { sonuk: 20, normal: 21, secili: 22, kopuk: 23, parlak: 24 }
const TIK_YARICAP = 5

function Kemer({ hat, durum, noktalar, gece, azHareket, ...olaylar }) {
  const geometri = useMemo(() => {
    const v = seritVerisi(noktalar)
    const g = new THREE.BufferGeometry()
    g.setAttribute('position', new THREE.BufferAttribute(v.konum, 3))
    g.setAttribute('yon', new THREE.BufferAttribute(v.yon, 3))
    g.setAttribute('kenar', new THREE.BufferAttribute(v.kenar, 1))
    g.setAttribute('uzaklik', new THREE.BufferAttribute(v.uzaklik, 1))
    g.setIndex(v.sira)
    return g
  }, [noktalar])
  const tikGeometrisi = useMemo(() => new THREE.TubeGeometry(
    new THREE.CatmullRomCurve3(noktalar.filter((_, i) => i % 4 === 0).map((p) => new THREE.Vector3(...p))), 24, TIK_YARICAP, 5), [noktalar])
  const malzeme = useMemo(() => new THREE.ShaderMaterial({
    vertexShader: KOSE, fragmentShader: PARCA, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    uniforms: Object.fromEntries(['yariPx', 'pikselOrani', 'opaklik', 'kalinPx', 'haleGucu', 'kesik', 'bosluk', 'zaman', 'hiz', 'akisGucu']
      .map((k) => [k, { value: 0 }]).concat([['aralik', { value: KEMER.akis.aralik }], ['renk', { value: new THREE.Color() }]])),
  }), [])
  useEffect(() => () => geometri.dispose(), [geometri])
  useEffect(() => () => tikGeometrisi.dispose(), [tikGeometrisi])
  useEffect(() => () => malzeme.dispose(), [malzeme])
  useEffect(() => {
    const u = malzeme.uniforms, kalin = hatKalinligi(hat.hiz_gbps)
    // Gölgelendirici rengi ekrana doğrudan yazar (ton eşleme yok): sRGB değeri verilir
    u.renk.value.set(hatRengi(hat, durum, !gece)).convertLinearToSRGB()
    u.kalinPx.value = kalin
    u.yariPx.value = kalin / 2 + KEMER.hale
    u.opaklik.value = hatOpakligi(hat, durum)
    u.haleGucu.value = KEMER.haleGucu[durum] * (gece ? 1 : 0.4)
    u.kesik.value = hat.yedek ? KEMER.kesik : 0
    u.bosluk.value = KEMER.bosluk
    u.hiz.value = KEMER.akis.hiz[durum] ?? 0
    u.akisGucu.value = azHareket ? 0 : KEMER.akis.guc[durum] ?? 0
    malzeme.blending = gece ? THREE.AdditiveBlending : THREE.NormalBlending
    malzeme.needsUpdate = true
  }, [malzeme, hat, durum, gece, azHareket])
  useFrame(({ clock, camera, size }) => {
    malzeme.uniforms.zaman.value = clock.elapsedTime
    malzeme.uniforms.pikselOrani.value = (2 * Math.tan((camera.fov * Math.PI) / 360)) / size.height
  })
  return (
    <>
      <mesh geometry={geometri} material={malzeme} renderOrder={SIRA[durum]} frustumCulled={false} raycast={() => null} />
      <mesh geometry={tikGeometrisi} visible={false} {...olaylar} />
    </>
  )
}

// liste: alan/kemer.js kemerler() çıktısı; olaylar hattın koduyla çağrılır
export function Kemerler({ liste, gece, onClick, onDoubleClick, onHoverDegis }) {
  const azHareket = useAzHareket()
  return liste.map((k) => (
    <Kemer key={k.hat.kod} hat={k.hat} durum={k.durum} noktalar={k.noktalar} gece={gece} azHareket={azHareket}
      onClick={(e) => { e.stopPropagation(); onClick(k.hat.kod, e) }}
      onDoubleClick={(e) => { e.stopPropagation(); onDoubleClick(k.hat.kod) }}
      onPointerOver={(e) => { e.stopPropagation(); onHoverDegis(e, k.hat.kod, true) }}
      onPointerMove={(e) => { e.stopPropagation(); onHoverDegis(e, k.hat.kod, true) }}
      onPointerOut={(e) => { e.stopPropagation(); onHoverDegis(e, k.hat.kod, false) }} />
  ))
}

// --- seçili binanın fiziksel güzergâhı: zeminde ince çizgi; ortak kanal kırmızı gölge + "ortak N m" ---
const ZEMIN_Y = 0.7
const PARCA_M = 120        // kameranın arkasına uzanan tek uzun parçada Line2 katmanları birbirinden kayıyordu
const yer = (yol, h = ZEMIN_Y) => sikla(yol, PARCA_M).map(([x, y]) => [x, h, -y])

function OrtakEtiketi({ konum, metin }) {
  const grup = useMemo(() => ({ current: null }), [])
  const v = useMemo(() => new THREE.Vector3(...konum), [konum])
  const { size } = useThree()
  // ~14 px yazı, uzaklıktan bağımsız
  useFrame(({ camera }) => grup.current?.scale.setScalar((camera.position.distanceTo(v) * 2 * Math.tan((camera.fov * Math.PI) / 360) * 14) / size.height))
  return (
    <group ref={(g) => { grup.current = g }} position={konum}>
      <Billboard>
        <mesh position={[0, 0.9, 0]} renderOrder={10001}>
          <planeGeometry args={[metin.length * 0.58 + 0.8, 1.6]} />
          <meshBasicMaterial color="#5A1216" transparent opacity={0.92} depthTest={false} depthWrite={false} fog={false} toneMapped={false} />
        </mesh>
        <Text font={YAZI_TIPI} fontSize={1} position={[0, 0.9, 0.01]} color="#FFE3E3" anchorX="center" anchorY="middle" renderOrder={10002}>
          {metin}
          <meshBasicMaterial attach="material" depthTest={false} depthWrite={false} fog={false} toneMapped={false} />
        </Text>
      </Billboard>
    </group>
  )
}

export function FizikselGuzergah({ cizgiler, ortaklar, gece }) {
  const ortak = { transparent: true, depthWrite: false, fog: false, raycast: () => null, toneMapped: false }
  const veri = useMemo(() => ({
    cizgiler: cizgiler.map((c) => ({ ...c, noktalar: yer(c.yol) })),
    golgeler: ortaklar.flatMap((o) => o.parcalar.map((p, i) => ({ anahtar: `${o.anahtar}:${i}`, noktalar: yer(p, ZEMIN_Y - 0.2) }))),
    etiketler: ortaklar.map((o) => {
      const boylar = o.parcalar.map(birikimliUzunluk)
      const i = boylar.reduce((e, b, j) => (b[b.length - 1] > boylar[e][boylar[e].length - 1] ? j : e), 0)      // en uzun bölüm
      const [x, y] = yolNoktasi(o.parcalar[i], boylar[i], boylar[i][boylar[i].length - 1] / 2)
      return { anahtar: o.anahtar, konum: [x, 3, -y], metin: `ortak ${o.metre.toLocaleString('tr-TR')} m` }
    }),
  }), [cizgiler, ortaklar])
  return (
    <>
      {veri.golgeler.map((g) => <Line key={g.anahtar} {...ortak} points={g.noktalar} color={ORTAK_KANAL_RENGI[gece ? 'gece' : 'gunduz']} lineWidth={16} renderOrder={10} />)}
      {veri.cizgiler.map(({ anahtar, hat, durum, noktalar }) => {
        const kesik = hat.yedek ? { dashed: true, dashSize: 14, gapSize: 11 } : {}
        return (
          <group key={`${anahtar}:${durum}`}>
            {!gece && <Line {...ortak} {...kesik} points={noktalar} color={KABLO_KENARI} lineWidth={4.5} opacity={0.7} renderOrder={11} />}
            <Line {...ortak} {...kesik} points={noktalar} color={hatRengi(hat, durum, !gece)} lineWidth={2.2} renderOrder={12} />
          </group>
        )
      })}
      {veri.etiketler.map((e) => <OrtakEtiketi key={e.anahtar} {...e} />)}
    </>
  )
}

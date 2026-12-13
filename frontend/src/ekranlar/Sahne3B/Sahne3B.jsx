import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import '../gorunum.css'
import { enlemBoylamMetre } from '../../alan/geo.js'
import { halkaYerelMetre, sinirKutusu, kenarPencereleri, kodHash } from './geo3d.js'
import { adliBinaMi, binaOlcekleri, gercekSekilMi, kameraUzakligi, parcaCatiCinsi, sinirHalkalari } from '../../alan/sahne3b.js'
import Bina from './Bina.jsx'
import Hat from './Hat.jsx'
import Cevre from './Cevre.jsx'
import Pencereler from './Pencereler.jsx'
import Etiketler from './Etiketler.jsx'
import { DURUM_RENK_3B, CEPHE_STILLERI } from '../../tasarim/renkler.js'
import { DURUM_AD, KAYNAK_AD } from '../../alan/etiketler.js'
import { kutuSekli } from '../../alan/bina_kutusu.js'
import { OMURGA_RENK } from '../../alan/kampus_turetme.js'

// Temsilî şekilli binalar okunabilirlik için büyütülür (en çok 1.6x, binalar arası en az 8 m); OpenStreetMap
// şekilleri gerçek ölçektedir. Karar ve hesap alan/sahne3b.js: binaOlcekleri (bina çakışma testi de onu kullanır).
const KAMERA_FOV = 38

// Kamera kümeleri (bölge düğmeleri) artık veriden gelir: alan/kampus_turetme.js: kameraKumeleri
// (binaların "bolge" alanı; yalnız veri merkezinden oluşan bölge en yakın kümeye katılır).
const TUM = 'TUM'

// Seçim değişince (ya da bölge/''Tüm kampüs'' düğmesiyle) kamerayı hedefe doğru YUMUŞAKÇA uçurur.
// Varışa yakın kendini durdurur; sonrasında OrbitControls'a tamamen serbest bırakır
// (yoksa kullanıcı fareyle döndürmeye çalışsa da kamera sürekli hedefe geri çekilir).
function KameraUcusu({ hedef, controlsRef }) {
  const { camera } = useThree()
  const aktif = useRef(false)
  const hedefPos = useRef(new THREE.Vector3())
  const hedefBak = useRef(new THREE.Vector3())

  useEffect(() => {
    if (!hedef) return
    hedefPos.current.set(...hedef.pos)
    hedefBak.current.set(...hedef.target)
    aktif.current = true
  }, [hedef])

  useFrame(() => {
    if (!aktif.current || !controlsRef.current) return
    camera.position.lerp(hedefPos.current, 0.07)
    controlsRef.current.target.lerp(hedefBak.current, 0.07)
    controlsRef.current.update()
    // Konum VE bakış noktası varınca durur. Eskiden yalnız konuma bakılıyordu: sahne zaten hedef konumda
    // açıldığı için uçuş ilk karede bitiyor, bakış noktası orijinde (veri merkezi ya da ilk bina) kalıyordu.
    if (camera.position.distanceTo(hedefPos.current) < 1.5
      && controlsRef.current.target.distanceTo(hedefBak.current) < 1.5) aktif.current = false
  })
  return null
}

// Sis, SABİT bir uzaklık aralığında değil, kameranın o anki bakış mesafesine göre ayarlanır:
// yakın binalar hiç sislenmez, yalnızca mesafenin birkaç katı ötesi (ufuk) hafifçe puslanır.
// Böylece uzaklaşınca bütün sahne bembeyaz kesilmez.
function SisAyari({ controlsRef }) {
  const { scene, camera } = useThree()
  useFrame(() => {
    if (!controlsRef.current || !scene.fog) return
    const d = camera.position.distanceTo(controlsRef.current.target)
    scene.fog.near = d * 1.6
    scene.fog.far = d * 5.5
  })
  return null
}

// Verilen bina alt kümesinin (ya da null ise tümünün) 3B sınır küresine göre ~45° eğik,
// fit-to-bounds bir kamera görünümü hesaplar.
function gorunumHesapla(binaVerisi, kodListesi, pay) {
  const altKume = kodListesi ? binaVerisi.filter((v) => kodListesi.includes(v.kod)) : binaVerisi
  if (!altKume.length) return null
  const xs = [], zs = []
  let maxH = 0
  altKume.forEach((v) => v.parcalar.forEach((p) => {
    maxH = Math.max(maxH, p.yukseklik)
    p.disYerel.forEach(([x, y]) => { xs.push(x); zs.push(-y) })
  }))
  const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs)
  const cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2, cy = maxH * 0.3
  const r = Math.max(30, Math.sqrt(((maxX - minX) / 2) ** 2 + ((maxZ - minZ) / 2) ** 2 + (maxH - cy) ** 2))
  const fovRad = (KAMERA_FOV * Math.PI) / 180
  const mesafe = (r / Math.sin(fovRad / 2)) * pay
  const yon = [0.5, Math.SQRT1_2, 0.5]
  return { pos: [cx + mesafe * yon[0], cy + mesafe * yon[1], cz + mesafe * yon[2]], target: [cx, cy, cz], mesafe, r }
}

// veriMerkezi: veri merkezi binasının kodu (3B orijini ve çatıdaki soğutma üniteleri)
// omurgaRenk: {bina kodu: renk} (veri merkezi + dağıtım binaları; halka ve etiket rengi)
// kameraKumeleri: {kumeler: [{anahtar, etiket, kodlar}], acilis} (bölgesi olmayan kampüste kumeler boş)
// sinir: kampüs sınırı (GeoJSON Feature) ya da null; varsa zemin sınır şeklinde çizilir
export default function Sahne3B({ binalar, hatlar, binaSekilleri, kopan, secili, setSecili, toggleKopan, durum,
  veriMerkezi, omurgaRenk, kameraKumeleri, sinir = null }) {
  const [ipucu, setIpucu] = useState(null)
  const [gece, setGece] = useState(false)
  const [kameraBolgesi, setKameraBolgesi] = useState(kameraKumeleri.acilis ?? TUM) // açılış: veri merkezinin kümesi
  const controlsRef = useRef()
  const kapRef = useRef()   // test kancası: data-gorunur-etiketler (React yeniden çizimi olmadan yazılır)
  const [enBoy, setEnBoy] = useState(1.4)   // sahnenin en/boy oranı: "Tüm kampüs" kamerası buna göre sığdırılır

  // 3B orijini veri merkezidir (yoksa ilk bina): bütün yerel metre koordinatları buna göre
  const merkez = useMemo(() => binalar.find((b) => b.kod === veriMerkezi) ?? binalar[0], [binalar, veriMerkezi])
  const turByKod = useMemo(() => Object.fromEntries(binalar.map((b) => [b.kod, b.tur])), [binalar])

  const sekilByKod = useMemo(() => {
    if (!binaSekilleri) return {}
    return Object.fromEntries(binaSekilleri.features.map((f) => [f.properties.kod, f]))
  }, [binaSekilleri])

  const binaVerisi = useMemo(() => {
    if (!merkez) return []

    // 1. geçiş: ölçeksiz (gerçek) taban verisi + anchor (OSM binalarında şeklin kendi ağırlık
    // merkezi — topoloji.csv noktası gerçek şekilden onlarca metre uzakta olabiliyor)
    const taslaklar = binalar.map((b) => {
      // Şekli olmayan bina (API'den eklenen) basit kutu olarak çizilir (ADR-029, alan/bina_kutusu.js)
      const f = sekilByKod[b.kod] ?? kutuSekli(b)
      const parcalarHam = f.properties.parcalar.map((pp) => ({
        disYerel: halkaYerelMetre(pp.d_poligon, merkez),
        yukseklik: pp.yukseklik_m, cam: pp.cam,
      }))
      let ankE, ankN
      if (f.properties.kaynak === 'OpenStreetMap') {
        const tum = parcalarHam.flatMap((p) => p.disYerel)
        ankE = tum.reduce((s, p) => s + p[0], 0) / tum.length
        ankN = tum.reduce((s, p) => s + p[1], 0) / tum.length
      } else {
        ;[ankE, ankN] = enlemBoylamMetre(Number(b.enlem), Number(b.boylam), merkez)
      }
      return { b, f, ankE, ankN, parcalarHam, gercek: gercekSekilMi(f) }
    }).filter(Boolean)

    // 2. geçiş: görsel ölçek. Temsilî şekil en çok 1.6x (komşuyla en az 8 m kalacak kadar), OpenStreetMap şekli
    // gerçek ölçek (1.0x). Kanat kutuları arasındaki tam mesafeyle hesaplanır; bkz. alan/sahne3b.js.
    const olcekByKod = binaOlcekleri(taslaklar.map((t) => ({ ...t, kod: t.b.kod })))

    // 3. geçiş: gerçek (çakışmasız) geometriyi, gövde (bütün kanatların birleşik sınır kutusu),
    // çatı dahil en üst yüksekliği ve cephe stilini üret
    return taslaklar.map((t) => {
      const olcek = olcekByKod[t.b.kod]
      const buyut = (pts) => pts.map(([x, y]) => [t.ankE + (x - t.ankE) * olcek, t.ankN + (y - t.ankN) * olcek])
      const parcalar = t.parcalarHam.map((pp) => {
        const disYerel = buyut(pp.disYerel)
        const kutu = sinirKutusu(disYerel)
        const genislik = kutu.maxX - kutu.minX
        const derinlik = kutu.maxY - kutu.minY
        return {
          disYerel, yukseklik: pp.yukseklik * olcek, cam: pp.cam,
          genislik, derinlik, alan: genislik * derinlik,
          merkez: [(kutu.minX + kutu.maxX) / 2, -(kutu.minY + kutu.maxY) / 2],
        }
      })
      const opaklar = parcalar.filter((p) => !p.cam)
      const govdeSinir = sinirKutusu(opaklar.flatMap((p) => p.disYerel))
      const govde = {
        merkez: [(govdeSinir.minX + govdeSinir.maxX) / 2, -(govdeSinir.minY + govdeSinir.maxY) / 2],
        genislik: govdeSinir.maxX - govdeSinir.minX, derinlik: govdeSinir.maxY - govdeSinir.minY,
      }
      const tur = turByKod[t.b.kod]
      // Fakülte ve idari binalar kiremit, tonoz şablonu tonoz, diğerleri (veri merkezi, destek binaları) düz çatı
      const catiTuru = t.f.properties.sablon === 'TONOZ' ? 'tonoz' : t.f.properties.sablon === 'KUTU' ? 'duz'
        : (tur === 'Fakülte' || tur === 'İdari') ? 'kiremit' : 'duz'
      // Her parça kendi çatısını alır: sınır kutusunu doldurmayan parçada (döndürülmüş/L/ince OSM şekli) kutuya
      // göre kurulan çatı binadan taşardı (B55, TEK); o parçada çatı şeklin üstüne düz çizilir.
      parcalar.forEach((p) => { p.cati = p.cam ? null : parcaCatiCinsi(p.disYerel, catiTuru) })
      // Etiket/hat gibi şeylerin çatıya gömülmemesi için çatı dahil en üst nokta
      const catiPayi = (p) => {
        if (p.cam) return 0
        if (p.cati === 'sekil') return 0.4
        if (p.cati === 'tonoz') return Math.min(p.genislik, p.derinlik) / 2
        if (p.cati === 'kiremit') return Math.max(2.4, Math.min(30, Math.min(p.genislik, p.derinlik) * 0.35))
        return 1.4 // düz + parapet payı
      }
      const yukseklikUst = Math.max(...parcalar.map((p) => p.yukseklik + catiPayi(p)))
      const yukseklikMax = Math.max(...parcalar.map((p) => p.yukseklik))
      const cepheStili = CEPHE_STILLERI[kodHash(t.b.kod) % CEPHE_STILLERI.length]
      return {
        kod: t.b.kod, ad: t.b.ad, tur, sablon: t.f.properties.sablon, kaynak: t.f.properties.kaynak,
        durum: durum(t.b.kod), parcalar, govde, catiTuru, olcek, cepheStili,
        veriMerkezi: t.b.kod === veriMerkezi, omurgaRenk: omurgaRenk[t.b.kod] ?? null,
        etiketPos: govde.merkez, yukseklikMax, yukseklikUst,
      }
    })
  }, [binalar, sekilByKod, merkez, turByKod, durum, veriMerkezi, omurgaRenk])

  const binaMerkezByKod = useMemo(
    () => Object.fromEntries(binaVerisi.map((v) => [v.kod, v.govde.merkez])),
    [binaVerisi]
  )
  const binaYukseklikByKod = useMemo(
    () => Object.fromEntries(binaVerisi.map((v) => [v.kod, v.yukseklikUst])),
    [binaVerisi]
  )

  const pencereKonumlari = useMemo(() => {
    const liste = []
    binaVerisi.forEach((v) => v.parcalar.forEach((p) => {
      if (p.cam) return
      const katSayisi = Math.max(1, Math.round(p.yukseklik / 3.5))
      kenarPencereleri(p.disYerel, katSayisi).forEach((pk) => liste.push({ ...pk, renk: v.cepheStili.pencereGunduz }))
    }))
    return liste
  }, [binaVerisi])

  const etiketListesi = useMemo(
    () => binaVerisi.map((v) => ({
      kod: v.kod, renk: v.omurgaRenk || '#20242B', adli: adliBinaMi(v.ad),
      pos: [v.etiketPos[0], v.yukseklikUst + 6, v.etiketPos[1]],
    })),
    [binaVerisi]
  )

  const aglantiDislama = useMemo(
    () => binaVerisi.map((v) => ({ x: v.govde.merkez[0], y: v.govde.merkez[1], r: Math.max(v.govde.genislik, v.govde.derinlik) / 2 + 6 })),
    [binaVerisi]
  )

  // Kampüsün tam sınır küresi — zemin/ızgara/ışık boyutu ve "Tüm kampüs" görünümü bundan gelir
  const { merkezX, merkezZ, yaricap, kureYaricap } = useMemo(() => {
    if (!binaVerisi.length) return { merkezX: 0, merkezZ: 0, yaricap: 300, kureYaricap: 400 }
    const xs = [], zs = []
    binaVerisi.forEach((v) => v.parcalar.forEach((p) => p.disYerel.forEach(([x, y]) => { xs.push(x); zs.push(-y) })))
    const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs)
    return {
      merkezX: (minX + maxX) / 2, merkezZ: (minZ + maxZ) / 2,
      yaricap: Math.max(maxX - minX, maxZ - minZ) / 2,
      kureYaricap: Math.hypot((maxX - minX) / 2, (maxZ - minZ) / 2),
    }
  }, [binaVerisi])

  // Kampüs sınırı yerel metrede (dış halkalar); zemin bu şekilde çizilir. Kamera binalara göre kalır.
  const sinirYerel = useMemo(
    () => (merkez ? sinirHalkalari(sinir, (halka) => halkaYerelMetre(halka, merkez)) : []),
    [sinir, merkez]
  )

  // "Tüm kampüs": hedef aynı (binaların ortası), uzaklık binaların köşeleri ekranın %90'ına sığacak kadar
  // (alan/sahne3b.js: kameraUzakligi). Kampüs sınırına değil binalara göre. Bölge görünümleri eski hesapla kalır.
  const tumGorunum = useMemo(() => {
    const g = gorunumHesapla(binaVerisi, null, 1.08)
    if (!g) return null
    const noktalar = binaVerisi.flatMap((v) => v.parcalar.flatMap((p) => p.disYerel.flatMap(([x, y]) => [[x, 0, -y], [x, p.yukseklik, -y]])))
    const yon = [0.5, Math.SQRT1_2, 0.5]
    const mesafe = kameraUzakligi({ noktalar, hedef: g.target, yon, fovDerece: KAMERA_FOV, enBoy })
    return { ...g, mesafe, pos: g.target.map((t, i) => t + yon[i] * mesafe) }
  }, [binaVerisi, enBoy])

  const gorunumler = useMemo(() => ({
    ...Object.fromEntries(kameraKumeleri.kumeler.map((k) => [k.anahtar, gorunumHesapla(binaVerisi, k.kodlar, 1.15)])),
    [TUM]: tumGorunum,
  }), [binaVerisi, kameraKumeleri, tumGorunum])

  const genelBakis = gorunumler[kameraKumeleri.acilis] || gorunumler[TUM]

  const hedefUcus = useMemo(() => {
    if (secili) {
      const v = binaVerisi.find((b) => b.kod === secili)
      if (v) {
        const [fx, fz] = v.govde.merkez
        const fy = v.yukseklikUst * 0.5
        const mesafe = Math.max(v.govde.genislik, v.govde.derinlik) * 2.4 + 25
        return { pos: [fx + mesafe * 0.6, fy + mesafe * 0.5, fz + mesafe * 0.6], target: [fx, fy, fz] }
      }
    }
    return gorunumler[kameraBolgesi] || gorunumler.TUM
  }, [secili, binaVerisi, gorunumler, kameraBolgesi])

  const hazir = Boolean(merkez && binaSekilleri && genelBakis)
  useEffect(() => {
    const kap = kapRef.current
    if (!hazir || !kap) return undefined
    const olc = () => { if (kap.clientHeight > 0) setEnBoy(kap.clientWidth / kap.clientHeight) }
    olc()
    const g = new ResizeObserver(olc)
    g.observe(kap)
    return () => g.disconnect()
  }, [hazir])

  if (!hazir) {
    return <div className="harita"><div className="yukleniyor-3b">3B sahne hazırlanıyor…</div></div>
  }

  const ipucuGoster = (e, icerik) => setIpucu({ x: e.clientX, y: e.clientY, icerik })
  const ipucuGizle = () => setIpucu(null)
  const bolgeyeGit = (bolge) => { setSecili(null); setKameraBolgesi(bolge) }

  return (
    <div className="harita" ref={kapRef} data-zemin={sinirYerel.length ? 'sinir' : 'kare'}>
      <Canvas shadows camera={{ position: genelBakis.pos, fov: KAMERA_FOV, near: 1, far: Math.max(yaricap, kureYaricap) * 9 }}>
        <color attach="background" args={[gece ? '#0F1420' : '#EEF1F4']} />
        <fog attach="fog" args={[gece ? '#0F1420' : '#EEF1F4', genelBakis.mesafe * 1.6, genelBakis.mesafe * 5.5]} />
        <ambientLight intensity={gece ? 0.16 : 0.6} />
        <hemisphereLight args={[gece ? '#1B2330' : '#E4ECF7', gece ? '#0C0E12' : '#CFCFCF', gece ? 0.22 : 0.45]} />
        <directionalLight
          position={[merkezX + kureYaricap, kureYaricap * 1.6, merkezZ + kureYaricap * 0.5]}
          intensity={gece ? 0.22 : 1.15}
          color={gece ? '#AEC2E8' : '#FFFFFF'}
          castShadow
          shadow-mapSize-width={2048} shadow-mapSize-height={2048}
          shadow-camera-left={-kureYaricap * 1.5} shadow-camera-right={kureYaricap * 1.5}
          shadow-camera-top={kureYaricap * 1.5} shadow-camera-bottom={-kureYaricap * 1.5}
          shadow-camera-far={kureYaricap * 6}
        />

        <Cevre merkezX={merkezX} merkezZ={merkezZ} boyut={Math.max(yaricap, kureYaricap) * 2.8} disla={aglantiDislama} gece={gece}
          sinirYerel={sinirYerel} />
        <Pencereler konumlar={pencereKonumlari} gece={gece}
          merkez3B={[merkezX, 10, merkezZ]} esikMesafe={kureYaricap * 1.8} />

        {binaVerisi.map((v) => (
          <Bina
            key={v.kod} veri={v} gece={gece}
            secili={secili === v.kod} hoverli={ipucu?.kod === v.kod}
            onClick={() => setSecili(v.kod)}
            onHoverDegis={(e, acik) => (acik ? ipucuGoster(e, { kod: v.kod, tip: 'bina' }) : ipucuGizle())}
          />
        ))}

        <Etiketler liste={etiketListesi} vurgulu={[secili, ipucu?.tip === 'bina' ? ipucu.kod : null]}
          onGorunurDegis={(kodlar) => kapRef.current?.setAttribute('data-gorunur-etiketler', kodlar)} />

        {hatlar.map((l) => {
          const m1 = binaMerkezByKod[l.a], m2 = binaMerkezByKod[l.b]
          if (!m1 || !m2) return null
          // Hat uçları, binanın GERÇEK (çatı dahil) yüksekliğinde başlar/biter
          const p1 = [m1[0], binaYukseklikByKod[l.a] + 0.3, m1[1]]
          const p2 = [m2[0], binaYukseklikByKod[l.b] + 0.3, m2[1]]
          return (
            <Hat
              key={l.kod} hat={l} p1={p1} p2={p2} gece={gece}
              kesildi={kopan.includes(l.kod)} hoverli={ipucu?.linkId === l.kod}
              onClick={() => toggleKopan(l.kod)}
              onHoverDegis={(e, acik) => (acik ? ipucuGoster(e, { linkId: l.kod, tip: 'hat' }) : ipucuGizle())}
            />
          )
        })}

        <OrbitControls ref={controlsRef} enableDamping dampingFactor={0.08}
          maxPolarAngle={Math.PI / 2.05} minDistance={kureYaricap * 0.08} maxDistance={gorunumler.TUM.mesafe * 1.8} />
        <KameraUcusu hedef={hedefUcus} controlsRef={controlsRef} />
        <SisAyari controlsRef={controlsRef} />
      </Canvas>

      {ipucu && (() => {
        if (ipucu.tip === 'bina') {
          const v = binaVerisi.find((b) => b.kod === ipucu.kod)
          if (!v) return null
          return (
            <div className="ipucu-3b" style={{ left: ipucu.x + 14, top: ipucu.y + 10 }}>
              <b>{v.kod}</b> · {v.ad}<br />
              {DURUM_AD[v.durum]}<br />
              <span className="ipucu-3b-kaynak">Şekil: {KAYNAK_AD[v.kaynak] || v.kaynak}</span>
            </div>
          )
        }
        const l = hatlar.find((x) => x.kod === ipucu.linkId)
        if (!l) return null
        const yedek = l.yedek
        const cekirdek = l.tur === 'DIST_CORE'
        return (
          <div className="ipucu-3b" style={{ left: ipucu.x + 14, top: ipucu.y + 10 }}>
            <b>{l.kod}</b> · {l.kaynak} → {l.hedef}<br />
            {cekirdek ? 'Dağıtım–çekirdek' : 'Bina hattı'} · {yedek ? 'yedek' : 'birincil'} · {l.hiz_gbps} Gbps
            {l.uzunluk_m ? ` · ~${l.uzunluk_m} m (tahmini)` : ''}<br />
            <i>{kopan.includes(l.kod) ? 'Tıkla: hattı onar' : 'Tıkla: hattı kopar'}</i>
          </div>
        )
      })()}

      <div className="bolge-kameralari">
        {[...kameraKumeleri.kumeler, { anahtar: TUM, etiket: 'Tüm kampüs' }].map((k) => (
          <button key={k.anahtar} className={!secili && kameraBolgesi === k.anahtar ? 'aktif' : ''} onClick={() => bolgeyeGit(k.anahtar)}>
            {k.etiket}
          </button>
        ))}
      </div>

      <div className="sahne-kontrolleri">
        <button onClick={() => setGece((g) => !g)}>{gece ? '☀ Gündüz' : '🌙 Gece'}</button>
      </div>

      <div className="lejant">
        <div><span className="nokta" style={{ background: DURUM_RENK_3B.ayakta }} />Ayakta</div>
        <div><span className="nokta" style={{ background: DURUM_RENK_3B.kismi }} />Kısmi</div>
        <div><span className="nokta" style={{ background: DURUM_RENK_3B.cevrimdisi }} />Çevrimdışı</div>
        {veriMerkezi && <div><span className="nokta" style={{ background: OMURGA_RENK.veriMerkezi }} />Veri merkezi ({veriMerkezi})</div>}
        <div><span className="nokta" style={{ background: OMURGA_RENK.dagitim }} />Dağıtım binası</div>
        <div className="lejant-kaynak">Bina şekilleri: © OpenStreetMap katkıcıları ve temsilî modeller; şekli olmayan binalar basit kutu; yükseklikler kat sayısından tahminidir. Temsilî binalar okunabilirlik için büyütülmüştür; OpenStreetMap şekilleri gerçek ölçektedir; konumlar gerçektir.</div>
      </div>
    </div>
  )
}

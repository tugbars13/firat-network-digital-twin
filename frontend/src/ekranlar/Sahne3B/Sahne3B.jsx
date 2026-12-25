import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { MapControls } from '@react-three/drei'
import * as THREE from 'three'
import '../gorunum.css'
import { enlemBoylamMetre } from '../../alan/geo.js'
import { halkaYerelMetre, sinirKutusu, kenarPencereleri, kodHash } from './geo3d.js'
import { adsizMi, binaEtiketi } from '../../alan/bina_adi.js'
import { seviyesi } from '../../alan/etiket_yerlesimi.js'
import { binaOlcekleri, gercekSekilMi, kameraUzakligi, parcaCatiCinsi, poligonAlani, sinirHalkalari, yogunOdak } from '../../alan/sahne3b.js'
import { overtureAtifMetni } from '../../alan/harita_sekli.js'
import { kapsamdaMi } from '../../alan/ag_kapsami.js'
import Bina from './Bina.jsx'
import BirlesikBinalar from './BirlesikBinalar.jsx'
import Kenarlar from './Kenarlar.jsx'
import { FizikselGuzergah, Kemerler } from './Kemerler3B.jsx'
import KabloLejanti from '../../bilesenler/KabloLejanti.jsx'
import { kemerler } from '../../alan/kemer.js'
import { useAzHareket } from '../../durum/azHareket.js'
import Cevre from './Cevre.jsx'
import Zemin from './Zemin.jsx'
import { ZEMIN_ADI, ZEMIN_SIRASI, zeminKatmanlari } from '../../alan/zemin3b.js'
import Pencereler from './Pencereler.jsx'
import HaritaKontrolleri, { EGIM_UST_RAD } from './HaritaKontrolleri.jsx'
import { EN_YAKIN_M, ipucuKapaliMi, ipucuKapat, kaydirmaKutusu, kuzeyeDonuk, surukleme } from '../../alan/harita_kontrol.js'
import Etiketler from './Etiketler.jsx'
import { DURUM_RENK_3B, CEPHE_STILLERI, SAHNE_3B, ZEMIN_3B } from '../../tasarim/renkler.js'
import { DURUM_AD, KAYNAK_AD } from '../../alan/etiketler.js'
import { kutuSekli } from '../../alan/bina_kutusu.js'
import { OMURGA_RENK } from '../../alan/kampus_turetme.js'

// Temsilî şekilli binalar okunabilirlik için büyütülür (en çok 1.6x, binalar arası en az 8 m); OpenStreetMap
// şekilleri gerçek ölçektedir. Karar ve hesap alan/sahne3b.js: binaOlcekleri (bina çakışma testi de onu kullanır).
const KAMERA_FOV = 38

// Kamera kümeleri (bölge düğmeleri) artık veriden gelir: alan/kampus_turetme.js: kameraKumeleri
// (binaların "bolge" alanı; yalnız veri merkezinden oluşan bölge en yakın kümeye katılır).
const TUM = 'TUM'
const YOGUN_ODAK_ORANI = 0.75   // yoğun odak, bütün kampüs uzaklığının en çok bu kadarıysa kullanılır

// Seçim değişince (ya da bölge/''Tüm kampüs'' düğmesiyle) kamerayı hedefe doğru YUMUŞAKÇA uçurur.
// Varışa yakın kendini durdurur; sonrasında kontrollere tamamen serbest bırakır
// (yoksa kullanıcı fareyle döndürmeye çalışsa da kamera sürekli hedefe geri çekilir).
// 14 Aralık (ADR-037): kullanıcı sürüklemeye/tekerleğe başlarsa uçuş hemen durur (durdurRef, kontrollerin 'start'ı).
function KameraUcusu({ hedef, controlsRef, durdurRef, aninda }) {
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

  useEffect(() => {
    durdurRef.current = () => { aktif.current = false }
    const c = controlsRef.current
    const dur = () => { aktif.current = false }
    c?.addEventListener('start', dur)
    return () => c?.removeEventListener('start', dur)
  })

  useFrame(() => {
    if (!aktif.current || !controlsRef.current) return
    camera.position.lerp(hedefPos.current, aninda ? 1 : 0.07)       // aninda: prefers-reduced-motion
    controlsRef.current.target.lerp(hedefBak.current, aninda ? 1 : 0.07)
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

// Güneş (14 Aralık, Seviye 1): sıcak yönlü ışık, KAMERANIN BAKTIĞI YERİ izler. Gölge haritası yalnız bu çevreyi kapsar
// (yarı genişlik = bakış mesafesinin %70'i, 120–700 m): 2,5 km'lik kampüsün tamamına gölge haritası yaymak gölgeleri
// bulanık ve pahalı yapardı; uzaktaki binaların gölgesi zaten ekranda birkaç pikseldir. Güneş güneybatıdan, 50° yukarıda.
const GUNES_YON = new THREE.Vector3(-0.55, 0.85, 0.45).normalize()
function Gunes({ controlsRef, gece }) {
  const isik = useRef()
  const { scene } = useThree()
  const sonYari = useRef(0)
  useEffect(() => {
    if (!isik.current) return undefined
    scene.add(isik.current.target)
    return () => { scene.remove(isik.current?.target) }
  }, [scene])
  useFrame(({ camera }) => {
    const l = isik.current, c = controlsRef.current
    if (!l || !c) return
    const hedef = c.target
    l.position.copy(hedef).addScaledVector(GUNES_YON, 1500)
    l.target.position.copy(hedef)
    l.target.updateMatrixWorld()
    const yari = Math.min(700, Math.max(120, camera.position.distanceTo(hedef) * 0.7))
    if (Math.abs(yari - sonYari.current) / yari > 0.08) {      // her karede değil, belirgin değişince
      const k = l.shadow.camera
      k.left = -yari; k.right = yari; k.top = yari; k.bottom = -yari
      k.updateProjectionMatrix()
      sonYari.current = yari
    }
  })
  return (
    <directionalLight ref={isik} castShadow intensity={gece ? 0.7 : 1.55} color={gece ? '#B8C8EE' : '#FFF1DC'}
      shadow-mapSize-width={2048} shadow-mapSize-height={2048} shadow-camera-near={10} shadow-camera-far={4000}
      shadow-bias={-0.0004} shadow-normalBias={0.6} shadow-radius={3} />
  )
}

// Test ve ölçüm kancası: sahne ilk kez çizilince kaba data-ilk-kare yazılır (açılış süresi; Playwright).
function IlkKare({ kapRef }) {
  const yazildi = useRef(false)
  useFrame(() => {
    if (yazildi.current || !kapRef.current) return
    yazildi.current = true
    kapRef.current.setAttribute('data-ilk-kare', String(Math.round(performance.now())))
  })
  return null
}

// Test kancası (14 Aralık): sahne kabına hatEkranKonumlari() fonksiyonu konur; çağrılınca her hattın orta noktasının
// ekrandaki yerini döner ([{kod, x, y}], tuvale göre piksel; kamera arkasındakiler yok). Playwright tuvalde bir hatta
// tıklayabilsin diye. Kare döngüsünde iş yapmaz (ilk denemede her 10 karede bir yazan sürüm etiket testini bozuyordu);
// yalnız test sorunca hesaplar.
function HatEkrani({ kapRef, tepeler }) {
  const get = useThree((d) => d.get)
  useEffect(() => {
    const kap = kapRef.current
    if (!kap) return undefined
    kap.hatEkranKonumlari = () => {
      const { camera, size } = get()
      const v = new THREE.Vector3()
      return tepeler.flatMap(({ kod, tepe }) => {
        v.set(...tepe).project(camera)
        if (v.z > 1) return []
        return [{ kod, x: Math.round((v.x + 1) / 2 * size.width), y: Math.round((1 - v.y) / 2 * size.height) }]
      })
    }
    return () => { delete kap.hatEkranKonumlari }
  }, [kapRef, tepeler, get])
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
// omurgaRenk: {bina kodu: renk} (veri merkezi + dağıtım binaları; halka rengi). binaAlanlari: {kod: m²} (etiket önceliği)
// kameraKumeleri: {kumeler: [{anahtar, etiket, kodlar}], acilis} (bölgesi olmayan kampüste kumeler boş)
// sinir: kampüs sınırı (GeoJSON Feature) ya da null; varsa zemin sınır şeklinde çizilir
// zemin: OSM zemini (GeoJSON FeatureCollection, /zemin) ya da null; varsa yol, yeşil alan … çizilir (Seviye 2)
// Hatta tek/çift tık hattı seçer (setSecili); koparmak yan paneldeki
// "Arıza simüle et" düğmesiyle olur (Mantıksal P4 ile aynı), bu yüzden simülasyon değiştirici (toggleKopan) burada yok.
// kablo.hatlar: [{hat, yol, durum}] (alan/kablo_yolu.js); 3B bunları çatıdan çatıya kemer olarak çizer (ADR-042). fiziksel: seçili
// binanın zemindeki güzergâhı {bina, cizgiler, ortaklar} ya da null; yerel metre, orijin sahneyle aynı (veri merkezi).
export default function Sahne3B({ binalar, hatlar, kablo, fiziksel = null, simAktif = false, binaSekilleri, overtureAtif = null, kopan, secili, setSecili, durum,
  veriMerkezi, omurgaRenk, binaAlanlari = {}, kameraKumeleri, sinir = null, zemin = null }) {
  const [ipucu, setIpucu] = useState(null)
  const [gece, setGece] = useState(true)          // ışık kemerleri koyu zeminde okunur; Gündüz düğmesi var
  const [kameraBolgesi, setKameraBolgesi] = useState(TUM) // açılış: yoğun bölgeye odaklı genel bakış (14 Aralık)
  const azHareket = useAzHareket()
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
      if (gercekSekilMi(f)) {        // gerçek taban izi (OSM ya da Overture): çapa şeklin kendi merkezi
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
      const kapsamda = kapsamdaMi(t.b)
      // Kapsam dışı bina sade: düz çatı şeklin üstünde (ADR-035; ≈300 binada mesh sayısını da düşürür)
      parcalar.forEach((p) => { p.cati = p.cam ? null : kapsamda ? parcaCatiCinsi(p.disYerel, catiTuru) : 'sekil' })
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
        veriMerkezi: t.b.kod === veriMerkezi, omurgaRenk: omurgaRenk[t.b.kod] ?? null, kapsamda, seviye: seviyesi(t.b), oncelik: t.b.etiket_onceligi ?? 2, gercek: t.gercek,
        etiketPos: govde.merkez, yukseklikMax, yukseklikUst,
      }
    })
  }, [binalar, sekilByKod, merkez, turByKod, durum, veriMerkezi, omurgaRenk])


  // Kemerler: çatıdan çatıya. Test kancası (HatEkrani) her kemerin tepe noktasını kullanır.
  const catilar = useMemo(() => Object.fromEntries(binaVerisi.map((v) => [v.kod, [v.govde.merkez[0], v.yukseklikUst, v.govde.merkez[1]]])), [binaVerisi])
  const kemerListesi = useMemo(() => kemerler(kablo.hatlar, catilar), [kablo, catilar])
  const hatTepeleri = useMemo(() => kemerListesi.map((k) => ({ kod: k.hat.kod, tepe: k.noktalar[k.noktalar.length >> 1] })), [kemerListesi])

  const pencereKonumlari = useMemo(() => {
    const liste = []
    // Pencereler yalnız ağ kapsamındaki binalarda: kapsam dışı bina sade (ADR-035) ve ~330 binada binlerce örnek olurdu
    binaVerisi.filter((v) => v.kapsamda).forEach((v) => v.parcalar.forEach((p) => {
      if (p.cam) return
      const katSayisi = Math.max(1, Math.round(p.yukseklik / 3.5))
      kenarPencereleri(p.disYerel, katSayisi).forEach((pk) => liste.push({ ...pk, renk: v.cepheStili.pencereGunduz }))
    }))
    return liste
  }, [binaVerisi])

  const etiketListesi = useMemo(
    () => binaVerisi.filter((v) => binaEtiketi(v)).map((v) => ({
      kod: v.kod, metin: binaEtiketi(v), seviye: v.seviye, oncelik: v.oncelik, alan: binaAlanlari[v.kod] ?? 0,
      pos: [v.etiketPos[0], v.yukseklikUst + 6, v.etiketPos[1]],
    })),
    [binaVerisi, binaAlanlari]
  )

  const aglantiDislama = useMemo(
    () => binaVerisi.map((v) => ({ x: v.govde.merkez[0], y: v.govde.merkez[1], r: Math.max(v.govde.genislik, v.govde.derinlik) / 2 + 6 })),
    [binaVerisi]
  )

  // Kampüsün tam sınır küresi — zemin/ızgara/ışık boyutu ve "Tüm kampüs" görünümü bundan gelir
  const { kaydirma, merkezX, merkezZ, yaricap, kureYaricap } = useMemo(() => {
    if (!binaVerisi.length) return { kaydirma: kaydirmaKutusu({ minX: 0, maxX: 0, minZ: 0, maxZ: 0 }), merkezX: 0, merkezZ: 0, yaricap: 300, kureYaricap: 400 }
    const xs = [], zs = []
    binaVerisi.forEach((v) => v.parcalar.forEach((p) => p.disYerel.forEach(([x, y]) => { xs.push(x); zs.push(-y) })))
    const minX = Math.min(...xs), maxX = Math.max(...xs), minZ = Math.min(...zs), maxZ = Math.max(...zs)
    return {
      kaydirma: kaydirmaKutusu({ minX, maxX, minZ, maxZ }),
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

  // Gerçek zemin (Seviye 2; OSM): yerel metrede katmanlar ve verinin kutusu. Yoksa (Fırat) Cevre'nin eski zemini.
  const zeminSiniflari = zemin?.properties?.siniflar ?? ZEMIN_SIRASI
  const zeminKatmani = useMemo(
    () => (merkez && zemin ? zeminKatmanlari(zemin, (h) => halkaYerelMetre(h, merkez)) : null),
    [zemin, merkez]
  )
  const zeminKutusu = useMemo(() => {
    const k = zemin?.properties?.kutu
    if (!merkez || !k) return null
    const [a, b] = [enlemBoylamMetre(k[0], k[1], merkez), enlemBoylamMetre(k[2], k[3], merkez)]
    return { minX: a[0], minY: a[1], maxX: b[0], maxY: b[1] }
  }, [zemin, merkez])
  const zeminSiniflariVar = zeminKatmani
    ? zeminSiniflari.filter((s) => zeminKatmani[s] && (zeminKatmani[s].alanlar.length || zeminKatmani[s].seritler.length))
    : []

  // "Tüm kampüs": hedef aynı (binaların ortası), uzaklık binaların köşeleri ekranın %90'ına sığacak kadar
  // (alan/sahne3b.js: kameraUzakligi). Kampüs sınırına değil binalara göre. Bölge görünümleri eski hesapla kalır.
  // 14 Aralık (Seviye 1): açılış ve "Tüm kampüs" = binaların YOĞUN olduğu bölge (taban alanının %80'i; alan/sahne3b.js:
  // yogunOdak), 45° eğik kuş bakışı (yön [0.5, 0.71, 0.5]). tamGorunum (bütün binalar) yalnız uzaklaşma sınırı içindir.
  const { tumGorunum, tamMesafe } = useMemo(() => {
    const yon = [0.5, Math.SQRT1_2, 0.5]
    const sigdir = (liste, hedef) => {
      const noktalar = liste.flatMap((v) => v.parcalar.flatMap((p) => p.disYerel.flatMap(([x, y]) => [[x, 0, -y], [x, p.yukseklik, -y]])))
      return kameraUzakligi({ noktalar, hedef, yon, fovDerece: KAMERA_FOV, enBoy })
    }
    const tam = gorunumHesapla(binaVerisi, null, 1.08)
    if (!tam) return { tumGorunum: null, tamMesafe: 0 }
    const tamMesafe = sigdir(binaVerisi, tam.target)
    const odak = yogunOdak(binaVerisi.map((v) => ({
      kod: v.kod, x: v.govde.merkez[0], z: v.govde.merkez[1],
      alan: v.parcalar.reduce((s, p) => s + (p.cam ? 0 : poligonAlani(p.disYerel)), 0),
    })))
    const secilen = binaVerisi.filter((v) => odak.kodlar.includes(v.kod))
    const hedef = [odak.merkez[0], tam.target[1], odak.merkez[1]]
    const yogunMesafe = sigdir(secilen, hedef)
    // Yoğun bölge kampüsün çoğuysa (Fırat örnek kampüsü: 20 bina yayılmış) bütün binalar gösterilir; yoğun odak ancak
    // belirgin biçimde yakınlaştırıyorsa (YOGUN_ODAK_ORANI) kullanılır. Yoksa kenardaki binalar (MUH, BIDB) kadraj dışı kalıyordu.
    if (yogunMesafe > tamMesafe * YOGUN_ODAK_ORANI) {
      return { tumGorunum: { ...tam, mesafe: tamMesafe, pos: tam.target.map((t, i) => t + yon[i] * tamMesafe) }, tamMesafe }
    }
    return { tumGorunum: { ...tam, target: hedef, mesafe: yogunMesafe, pos: hedef.map((t, i) => t + yon[i] * yogunMesafe) }, tamMesafe }
  }, [binaVerisi, enBoy])

  const gorunumler = useMemo(() => ({
    ...Object.fromEntries(kameraKumeleri.kumeler.map((k) => [k.anahtar, gorunumHesapla(binaVerisi, k.kodlar, 1.15)])),
    [TUM]: tumGorunum,
  }), [binaVerisi, kameraKumeleri, tumGorunum])

  const genelBakis = gorunumler[TUM]

  // Kapsam dışı binalar tek birleşik ağda (BirlesikBinalar); seçili olan ayrı çizilir (vurgu rengi alsın)
  const birlesik = useMemo(() => binaVerisi.filter((v) => !v.kapsamda && v.kod !== secili), [binaVerisi, secili])
  const tekTek = useMemo(() => binaVerisi.filter((v) => v.kapsamda || v.kod === secili), [binaVerisi, secili])

  // Kamera uçuşu (ADR-037): açık bir istek. Uçuş olur: ilk açılış (genel bakış), dışarıdan gelen seçim (panel, adres,
  // Harita'dan geçiş), çift tık, bölge/"Görünümü sıfırla"/pusula düğmeleri. 3B'de TEK tıkla seçim kamerayı oynatmaz
  // (harita standardı: tıklama seçer, çift tıklama yaklaşır).
  const [ucus, setUcus] = useState(null)
  const icSecim = useRef(false)            // bu seçim 3B'deki tek tıktan geldi: uçma
  const ilkUcus = useRef(false)
  const kullaniciOynadi = useRef(false)    // kullanıcı kamerayı oynattıysa genel bakış yeniden hesaplanınca uçma
  const ucusDurdur = useRef(() => {})
  const binaUcusu = (v) => {
    const [fx, fz] = v.govde.merkez
    const fy = v.yukseklikUst * 0.5
    const mesafe = Math.max(v.govde.genislik, v.govde.derinlik) * 2.4 + 25
    return { pos: [fx + mesafe * 0.6, fy + mesafe * 0.5, fz + mesafe * 0.6], target: [fx, fy, fz] }
  }

  const hazir = Boolean(merkez && binaSekilleri && genelBakis)
  useEffect(() => {
    if (!hazir) return
    if (icSecim.current) { icSecim.current = false; return }
    const v = secili && binaVerisi.find((b) => b.kod === secili)
    if (v) setUcus(binaUcusu(v))
    else if (!ilkUcus.current) setUcus(genelBakis)
    ilkUcus.current = true
  }, [secili, hazir]) // eslint-disable-line react-hooks/exhaustive-deps
  // Sahne ölçüldükçe (en/boy) genel bakış yeniden hesaplanır: kullanıcı henüz kamerayı oynatmadıysa ona uç
  useEffect(() => {
    if (hazir && ilkUcus.current && !kullaniciOynadi.current && !secili && kameraBolgesi === TUM) setUcus(genelBakis)
  }, [genelBakis]) // eslint-disable-line react-hooks/exhaustive-deps

  // Fiziksel güzergâh açılınca bütün yol kadraja girer (bina yakınındayken yolun çoğu ekran dışındaydı)
  const fizikselBina = fiziksel?.bina ?? null
  useEffect(() => {
    if (!hazir || !fizikselBina) return
    const noktalar = fiziksel.cizgiler.flatMap((c) => c.yol.map(([x, y]) => [x, 0, -y]))
    const orta = (e) => (Math.min(...noktalar.map((n) => n[e])) + Math.max(...noktalar.map((n) => n[e]))) / 2
    const hedef = [orta(0), 0, orta(2)], yon = [0.42, 0.81, 0.41]
    const mesafe = kameraUzakligi({ noktalar, hedef, yon, fovDerece: KAMERA_FOV, enBoy, doluluk: 0.8 })
    setUcus({ pos: hedef.map((t, i) => t + yon[i] * mesafe), target: hedef })
  }, [fizikselBina, hazir]) // eslint-disable-line react-hooks/exhaustive-deps

  const [ipucuAcik, setIpucuAcik] = useState(() => !ipucuKapaliMi())
  const pusulaRef = useRef()
  const etkilesim = useRef(() => { kullaniciOynadi.current = true; ucusDurdur.current() }).current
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
  const bolgeyeGit = (bolge) => { setSecili(null); setKameraBolgesi(bolge); setUcus({ ...gorunumler[bolge] }) }
  // Tek tık: seç (kamera oynamaz); sürükleme sonrası gelen tıklama yok sayılır (R3F onu da gönderir)
  const binaTikla = (kod, e) => {
    if (surukleme(e?.delta)) return
    if (kod !== secili) icSecim.current = true
    setSecili(kod)
  }
  // Hat seçimi (14 Aralık): adrese hattın kodu yazılır (?secili=); panel hattın bilgisini ve "Arıza simüle et"i gösterir.
  // Hat seçiliyken bina seçimi boştur (GorunumDuzeni), bu yüzden uçuş etkisi bir şey yapmaz: kamera yerinde kalır.
  const hatTikla = (kod, e) => {
    if (surukleme(e?.delta)) return
    setSecili(kod)
  }
  // Çift tık: seç ve binaya uç
  const binayaUc = (kod) => {
    const v = binaVerisi.find((b) => b.kod === kod)
    if (kod !== secili) icSecim.current = true
    setSecili(kod)
    if (v) setUcus(binaUcusu(v))
  }
  const sifirla = () => { setKameraBolgesi(TUM); setUcus({ ...genelBakis }) }
  const kuzeyeDon = () => {
    const c = controlsRef.current
    if (!c) return
    setUcus({ pos: kuzeyeDonuk(c.object.position.toArray(), c.target.toArray()), target: c.target.toArray() })
  }
  const ipucuKapa = () => { ipucuKapat(); setIpucuAcik(false) }
  const enUzak = Math.max(gorunumler.TUM.mesafe * 1.8, tamMesafe * 1.3)

  return (
    <div className="sahne-duzeni">
      {/* Bölge düğmeleri sahnenin ÜSTÜNDE ayrı bir şerittir: tuvalin üstüne binmez, etiketleri örtemez. Atıf (ODbL) açıklama
          kutusu kapalıyken de görünür kalmalı; bu yüzden o da burada. */}
      <div className="bolge-kameralari">
        {[...kameraKumeleri.kumeler, { anahtar: TUM, etiket: 'Tüm kampüs' }].map((k) => (
          <button key={k.anahtar} className={!secili && kameraBolgesi === k.anahtar ? 'aktif' : ''} onClick={() => bolgeyeGit(k.anahtar)}>
            {k.etiket}
          </button>
        ))}
        <span className="atif-3b">© OpenStreetMap katkıcıları{overtureAtif ? ', Overture Maps Foundation' : ''} (ODbL)</span>
      </div>
    <div className="harita" ref={kapRef} data-zemin={sinirYerel.length ? 'sinir' : 'kare'}
      data-gece={gece} data-kemer={kemerListesi.length} data-ortak-kanal={fiziksel?.ortaklar.map((o) => `${o.anahtar}:${o.metre}`).join(',')}>
      <Canvas shadows="percentage" onPointerDown={() => { kullaniciOynadi.current = true }} camera={{ position: genelBakis.pos, fov: KAMERA_FOV, near: 1, far: Math.max(yaricap, kureYaricap) * 9 }}>
        {/* Gökyüzü ve sis aynı renk: ufuk yumuşakça kaybolur (derinlik). Seviye 1, 14 Aralık */}
        <color attach="background" args={[gece ? SAHNE_3B.gokyuzu.gece : SAHNE_3B.gokyuzu.gunduz]} />
        <fog attach="fog" args={[gece ? SAHNE_3B.gokyuzu.gece : SAHNE_3B.gokyuzu.gunduz, genelBakis.mesafe * 1.4, genelBakis.mesafe * 5]} />
        {/* Gece: ay ışığı (soğuk, düşük); binalar ve zemin seçilsin, pencereler yine öne çıksın */}
        <ambientLight intensity={gece ? 1.1 : 0.42} color={gece ? '#9FB2D6' : '#FFFFFF'} />
        <hemisphereLight args={[gece ? '#5A6E96' : '#DCE8F6', gece ? '#15181D' : '#B9B4A4', gece ? 0.9 : 0.55]} />
        <Gunes controlsRef={controlsRef} gece={gece} />
        <IlkKare kapRef={kapRef} />

        <Cevre merkezX={merkezX} merkezZ={merkezZ} boyut={Math.max(yaricap, kureYaricap) * 2.8} disla={aglantiDislama} gece={gece}
          sinirYerel={sinirYerel} agacsiz={!!zeminKatmani} />
        {zeminKatmani && <Zemin katmanlar={zeminKatmani} siniflar={zeminSiniflari} kutu={zeminKutusu}
          sinirYerel={sinirYerel} disla={aglantiDislama} gece={gece} />}
        <Pencereler konumlar={pencereKonumlari} gece={gece}
          merkez3B={[merkezX, 10, merkezZ]} esikMesafe={kureYaricap * 1.8} />

        <BirlesikBinalar binalar={birlesik} gece={gece} onClick={binaTikla} onDoubleClick={binayaUc}
          onHoverDegis={(e, kod, acik) => (acik ? ipucuGoster(e, { kod, tip: 'bina' }) : ipucuGizle())} />
        <Kenarlar binalar={binaVerisi} gece={gece} />
        {tekTek.map((v) => (
          <Bina
            key={v.kod} veri={v} gece={gece}
            secili={secili === v.kod} hoverli={ipucu?.kod === v.kod}
            onClick={(e) => binaTikla(v.kod, e)} onDoubleClick={() => binayaUc(v.kod)}
            onHoverDegis={(e, acik) => (acik ? ipucuGoster(e, { kod: v.kod, tip: 'bina' }) : ipucuGizle())}
          />
        ))}

        <Etiketler liste={etiketListesi} genelMesafe={genelBakis.mesafe} secili={secili} gece={gece}
          onGorunurDegis={(kodlar, kutular) => {
            kapRef.current?.setAttribute('data-gorunur-etiketler', kodlar)
            kapRef.current?.setAttribute('data-etiket-kutulari', JSON.stringify(kutular))
          }} />

        {/* Hat: tek tık seçer (sürükleme sonrası tık yok sayılır), çift tık da yalnız seçer: uçuş yok, koparma yok */}
        <Kemerler liste={kemerListesi} gece={gece} onClick={hatTikla} onDoubleClick={hatTikla}
          onHoverDegis={(e, kod, acik) => (acik ? ipucuGoster(e, { linkId: kod, tip: 'hat' }) : ipucuGizle())} />
        {fiziksel && <FizikselGuzergah {...fiziksel} gece={gece} />}
        <HatEkrani kapRef={kapRef} tepeler={hatTepeleri} />

        {/* Harita standardı (ADR-037): sol sürükle kaydır (yer düzleminde), sağ ya da Ctrl + sol döndür/eğ; tekerlek
            HaritaKontrolleri'nde (imlece, normalize). Kaydırma, three'nin kendi hesabıyla bakış mesafesiyle ölçeklenir:
            uzakken hızlı, yakınken yavaş. Eğim dikeyden 0–75°. */}
        <MapControls ref={controlsRef} makeDefault enableDamping dampingFactor={0.09} screenSpacePanning={false}
          minPolarAngle={0} maxPolarAngle={EGIM_UST_RAD} minDistance={EN_YAKIN_M} maxDistance={enUzak} />
        <HaritaKontrolleri controlsRef={controlsRef} enYakin={EN_YAKIN_M} enUzak={enUzak} kutu={kaydirma}
          kapRef={kapRef} pusulaRef={pusulaRef} onEtkilesim={etkilesim} />
        <KameraUcusu hedef={ucus} controlsRef={controlsRef} durdurRef={ucusDurdur} aninda={azHareket} />
        <SisAyari controlsRef={controlsRef} />
      </Canvas>

      {ipucu && (() => {
        if (ipucu.tip === 'bina') {
          const v = binaVerisi.find((b) => b.kod === ipucu.kod)
          if (!v || adsizMi(v)) return null          // adı olmayan yapıda ipucu yok
          return (
            <div className="ipucu-3b" style={{ left: ipucu.x + 14, top: ipucu.y + 10 }}>
              <b>{v.ad}</b><br />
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
            <i>Tıkla: seç{kopan.includes(l.kod) ? ' · kopuk (simülasyon)' : ''}</i>
          </div>
        )
      })()}

      <div className="sahne-kontrolleri">
        <button onClick={() => setGece((g) => !g)}>{gece ? '☀ Gündüz' : '🌙 Gece'}</button>
      </div>

      {/* Pusula (iğne kuzeyi gösterir; tıkla: kuzey yukarı) ve görünümü sıfırla. Harita standardı, sağ alt. */}
      <div className="gezinme-kontrolleri">
        <button className="pusula" onClick={kuzeyeDon} title="Kuzeye döndür" aria-label="Pusula: kuzeye döndür">
          <span ref={pusulaRef} className="pusula-igne" aria-hidden="true"><i className="kuzey" /><i className="guney" /></span>
          <span className="pusula-n" aria-hidden="true">K</span>
        </button>
        <button className="sifirla" onClick={sifirla} title="Görünümü sıfırla" aria-label="Görünümü sıfırla">⟲ Görünümü sıfırla</button>
      </div>

      {ipucuAcik && (
        <div className="gezinme-ipucu" role="note">
          <span>Sürükle: kaydır · Tekerlek/iki parmak: yakınlaş · Sağ tık ya da Ctrl+sürükle: döndür · Çift tık: binaya git · Hatta tık: seç</span>
          <button onClick={ipucuKapa} aria-label="İpucunu kapat" title="Kapat">✕</button>
        </div>
      )}

      <details className="lejant">
        <summary>Açıklama</summary>
        <KabloLejanti gorunum="3B" simAktif={simAktif} gunduz={!gece} />
        {/* Ağı olan bina yoksa (haritadan yeni gelen kampüs) durum ve omurga satırları gösterilmez */}
        {binaVerisi.some((v) => v.kapsamda) && <>
          <div><span className="nokta" style={{ background: DURUM_RENK_3B.ayakta }} />Ayakta</div>
          <div><span className="nokta" style={{ background: DURUM_RENK_3B.kismi }} />Kısmi</div>
          <div><span className="nokta" style={{ background: DURUM_RENK_3B.cevrimdisi }} />Çevrimdışı</div>
        </>}
        {veriMerkezi && <div><span className="nokta" style={{ background: OMURGA_RENK.veriMerkezi }} />Veri merkezi ({veriMerkezi})</div>}
        {Object.values(omurgaRenk).includes(OMURGA_RENK.dagitim) && <div><span className="nokta" style={{ background: OMURGA_RENK.dagitim }} />Dağıtım binası</div>}
        {zeminSiniflariVar.length > 0 && (
          <div className="lejant-zemin">
            {zeminSiniflariVar.map((s) => (
              <span key={s}><span className="kare" style={{ background: ZEMIN_3B[s][gece ? 1 : 0] }} />{ZEMIN_ADI[s]}</span>
            ))}
          </div>
        )}
        {binaVerisi.some((v) => !v.kapsamda) && <div><span className="nokta" style={{ background: SAHNE_3B.kapsamDisiDuvar[gece ? 'gece' : 'gunduz'] }} />Ağ kapsamı dışında</div>}
        <div className="lejant-kaynak">
          Bina şekilleri: © OpenStreetMap katkıcıları{overtureAtif ? `, ${overtureAtifMetni(overtureAtif)}` : ''}
          {binaVerisi.some((v) => !v.gercek) ? ' ve temsilî modeller (okunabilirlik için ölçeklenmiş; şekli olmayan bina basit kutu)' : ''}.
          {' '}Gerçek şekiller gerçek ölçektedir; yükseklikler kat sayısından tahminidir; konumlar gerçektir.
          {zemin && <><br />Zemin (yol, yeşil alan, orman, saha, otopark, su): {zemin.properties?.kaynak ?? '© OpenStreetMap katkıcıları (ODbL)'}. Yol genişlikleri yol sınıfından tahminidir.</>}
        </div>
      </details>
    </div>
    </div>
  )
}

// Ağ kapsamı dışındaki binaların TEK ağda (mesh) çizimi (14 Aralık, 3B Seviye 1).
//
// Neden? Overture'dan gelen kampüste ~330 bina var; her biri ayrı bileşen olunca duvar + çatı = ~650 çizim çağrısı ve
// 650 useFrame. Kapsam dışı binanın durumu ve animasyonu yoktur (ağı yok), bu yüzden hepsi tek geometride birleştirilir:
// bir çizim çağrısı. Renk köşe rengiyle verilir: yukarı bakan yüzler (çatı) türe göre soluk kiremit ya da açık sıcak gri, yan yüzler (cephe) soluk krem.
// Tıklama ve üzerine gelme: three.js isabet eden üçgenin sırasını (faceIndex) verir; hangi binaya ait olduğu, bina
// başına üçgen sayısının birikimli listesinde ikili aramayla bulunur (birikimliUcgenler → binaBul).
// Bedeli: birleşik binada üzerine gelince renk değişmez (ipucu yine görünür); seçili bina birleşik ağdan çıkarılıp ayrı
// çizilir (seçim değişince birleşik ağ yeniden kurulur; geometriler önbellekte olduğu için yalnız birleştirme yapılır).
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { SAHNE_3B } from '../../tasarim/renkler.js'
import { catiRengiCinsi } from '../../alan/sahne3b.js'

const ONBELLEK = new WeakMap()     // parça nesnesi → {renk anahtarı: dünya koordinatında, renkli geometri}

function parcaGeometrisi(p, duvar, cati) {
  const anahtar = duvar.getHexString() + cati.getHexString()
  const kayit = ONBELLEK.get(p) ?? {}
  if (kayit[anahtar]) return kayit[anahtar]
  const sekil = new THREE.Shape(p.disYerel.map(([x, y]) => new THREE.Vector2(x, y)))
  const g = new THREE.ExtrudeGeometry(sekil, { depth: p.yukseklik + 0.4, bevelEnabled: false, steps: 1 })
  g.rotateX(-Math.PI / 2)                       // Bina.jsx'teki mesh dönüşüyle aynı: shape y → dünya -z
  const n = g.getAttribute('normal')
  const renk = new Float32Array(n.count * 3)
  for (let i = 0; i < n.count; i++) {
    const c = n.getY(i) > 0.5 ? cati : duvar
    renk[i * 3] = c.r; renk[i * 3 + 1] = c.g; renk[i * 3 + 2] = c.b
  }
  g.setAttribute('color', new THREE.BufferAttribute(renk, 3))
  g.deleteAttribute('uv')
  ONBELLEK.set(p, { ...kayit, [anahtar]: g })
  return g
}

/** Bina başına birikimli üçgen sayısı: [{kod, son}] (son: o binanın son üçgeninden SONRAKİ sıra). Saf, test edilir. */
export function birikimliUcgenler(binalar) {
  let toplam = 0
  return binalar.map((b) => { toplam += b.ucgen; return { kod: b.kod, son: toplam } })
}

/** faceIndex → bina kodu (ikili arama). */
export function binaBul(birikim, ucgen) {
  let lo = 0, hi = birikim.length - 1
  while (lo < hi) {
    const orta = (lo + hi) >> 1
    if (ucgen < birikim[orta].son) hi = orta; else lo = orta + 1
  }
  return birikim[lo]?.kod ?? null
}

export default function BirlesikBinalar({ binalar, gece, onClick, onDoubleClick, onHoverDegis }) {
  const { geometri, birikim } = useMemo(() => {
    const duvar = new THREE.Color(SAHNE_3B.kapsamDisiDuvar[gece ? 'gece' : 'gunduz'])
    const griCati = new THREE.Color(gece ? SAHNE_3B.kapsamDisiCati.gece : SAHNE_3B.kapsamDisiCati.gunduz)
    const kiremitCati = new THREE.Color(SAHNE_3B.kiremitSoluk[gece ? 'gece' : 'gunduz'])   // türe göre (catiRengiCinsi)
    const liste = []
    const sayim = []
    binalar.forEach((v) => {
      let ucgen = 0
      const cati = catiRengiCinsi(v.tur) === 'kiremit' ? kiremitCati : griCati
      v.parcalar.forEach((p) => {
        if (p.cam) return
        const g = parcaGeometrisi(p, duvar, cati)
        liste.push(g)
        ucgen += g.getAttribute('position').count / 3
      })
      sayim.push({ kod: v.kod, ucgen })
    })
    if (!liste.length) return { geometri: null, birikim: [] }
    return { geometri: mergeGeometries(liste, false), birikim: birikimliUcgenler(sayim) }
  }, [binalar, gece])

  useEffect(() => () => geometri?.dispose(), [geometri])   // birleşik kopya; parça geometrileri önbellekte kalır
  if (!geometri) return null
  const kod = (e) => binaBul(birikim, e.faceIndex)
  return (
    <mesh geometry={geometri} castShadow receiveShadow
      onClick={(e) => { e.stopPropagation(); const k = kod(e); if (k) onClick(k, e) }}
      onDoubleClick={(e) => { e.stopPropagation(); const k = kod(e); if (k) onDoubleClick?.(k, e) }}
      onPointerMove={(e) => { e.stopPropagation(); const k = kod(e); if (k) onHoverDegis(e, k, true) }}
      onPointerOut={(e) => onHoverDegis(e, null, false)}>
      <meshStandardMaterial vertexColors roughness={0.9} metalness={0} />
    </mesh>
  )
}

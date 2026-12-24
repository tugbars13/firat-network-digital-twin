// 3B gezinme (14 Aralık, ADR-037): harita standardı. Fare düğmeleri drei MapControls'ta (sol: kaydır, sağ ya da
// Ctrl + sol: döndür/eğ); bu bileşen MapControls'un YAPMADIKLARINI yapar:
//   1. Tekerlek/trackpad: olay normalize edilir (alan/harita_kontrol.js: tekerlekAdimi), birikir ve karelere
//      yayılarak (yumusakAdim) İMLECİN altındaki yer noktasına doğru uygulanır. MapControls'un kendi tekerleği
//      kapatılmaz (dokunmatik pinch onunla çalışır) ama wheel olayı ondan ÖNCE (yakalama evresinde, kapsayıcıda)
//      yakalanıp durdurulur: iki yakınlaşma üst üste binmez.
//   2. Sınırlar: bakış noktası kampüs kutusunda kalır (kamera aynı miktar kayar, açı değişmez); mesafe enYakin–enUzak.
//   3. Pusula iğnesi ve test/ölçüm için data-kamera özniteliği (React yeniden çizimi yok: doğrudan DOM).
// Neden kendi tekerleğimiz? MapControls (three-stdlib) imlece yakınlaşmayı desteklemiyor ve her wheel olayını aynı
// adımla işliyor: trackpad'in saniyede onlarca küçük olayı yakınlaşmayı zıplatıyordu.
import { useEffect, useRef } from 'react'
import { useFrame, useThree } from '@react-three/fiber'
import * as THREE from 'three'
import { EGIM_UST_DERECE, hedefiSinirla, noktayaYakinlas, pusulaAcisi, sinirliOlcek, tekerlekAdimi, yumusakAdim }
  from '../../alan/harita_kontrol.js'

const YER = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0)

export default function HaritaKontrolleri({ controlsRef, enYakin, enUzak, kutu, kapRef, pusulaRef, onEtkilesim }) {
  const { camera, gl } = useThree()
  const bekleyen = useRef(0)
  const nokta = useRef(new THREE.Vector3())
  const sayac = useRef(0)

  useEffect(() => {
    const kap = gl.domElement.parentElement
    const isin = new THREE.Raycaster()
    const tekerlek = (e) => {
      if (!controlsRef.current) return
      e.preventDefault()
      e.stopPropagation()                 // MapControls'un kendi tekerleğine gitmesin
      onEtkilesim?.()
      const r = gl.domElement.getBoundingClientRect()
      isin.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera)
      // İmleç gökyüzüne bakıyorsa (yerle kesişmez) bakış noktasına yakınlaşılır
      if (!isin.ray.intersectPlane(YER, nokta.current)) nokta.current.copy(controlsRef.current.target)
      bekleyen.current += tekerlekAdimi(e)
    }
    kap.addEventListener('wheel', tekerlek, { capture: true, passive: false })
    return () => kap.removeEventListener('wheel', tekerlek, { capture: true })
  }, [gl, camera, controlsRef, onEtkilesim])

  useFrame((_, dt) => {
    const c = controlsRef.current
    if (!c) return
    if (bekleyen.current !== 0) {
      const adim = yumusakAdim(bekleyen.current, dt)
      bekleyen.current -= adim
      if (Math.abs(bekleyen.current) < 1e-4) bekleyen.current = 0
      const mesafe = camera.position.distanceTo(c.target)
      const olcek = sinirliOlcek(mesafe, Math.exp(adim), enYakin, enUzak)
      const y = noktayaYakinlas(camera.position.toArray(), c.target.toArray(), nokta.current.toArray(), olcek)
      camera.position.fromArray(y.kamera)
      c.target.fromArray(y.hedef)
      c.update()
    }
    const s = hedefiSinirla(c.target.toArray(), kutu)
    if (s.kayma[0] || s.kayma[2]) {
      c.target.fromArray(s.hedef)
      camera.position.add(new THREE.Vector3(...s.kayma))
      c.update()
    }
    const kam = camera.position.toArray(), hed = c.target.toArray()
    if (pusulaRef.current) pusulaRef.current.style.transform = `rotate(${pusulaAcisi(kam, hed).toFixed(1)}deg)`
    if (++sayac.current % 6 === 0 && kapRef.current) {
      const mesafe = camera.position.distanceTo(c.target)
      const egim = THREE.MathUtils.radToDeg(c.getPolarAngle())
      kapRef.current.setAttribute('data-kamera', [hed[0], hed[2], mesafe, egim].map((v) => v.toFixed(1)).join(','))
    }
  })
  return null
}

export const EGIM_UST_RAD = THREE.MathUtils.degToRad(EGIM_UST_DERECE)

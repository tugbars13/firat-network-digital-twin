// Port doluluk çubuğu: kullanılan / kapasite. Kapasite yoksa (modeli atanmamış cihaz, ör. CSV deposu) yalnız sayı.
// Renk: %90 ve üstü kırmızı (yeni kablo için yer kalmıyor), %75 ve üstü sarı, altı yeşil (tasarım varsayımı eşikleri).
import s from './PortCubugu.module.css'

export function doluluk(kullanilan, kapasite) {
  if (!kapasite) return null
  const oran = Math.min(1, kullanilan / kapasite)
  return { oran, seviye: oran >= 0.9 ? 'hata' : oran >= 0.75 ? 'uyari' : 'iyi' }
}

export default function PortCubugu({ port }) {
  if (!port) return null
  const d = doluluk(port.kullanilan, port.kapasite)
  if (!d) return <p className={s.not}><b>{port.kullanilan}</b> port kullanılıyor · kapasite bilinmiyor (model atanmamış)</p>
  return (
    <div className={s.kutu}>
      <div className={s.cubuk} role="meter" aria-valuemin={0} aria-valuemax={port.kapasite} aria-valuenow={port.kullanilan}
        aria-label={`Port doluluğu: ${port.kullanilan} / ${port.kapasite}`}>
        <span className={`${s.dolu} ${s[d.seviye]}`} style={{ width: `${d.oran * 100}%` }} />
      </div>
      <p className={s.not}><b>{port.kullanilan}</b> / {port.kapasite} port dolu · <b>{port.bos}</b> boş</p>
    </div>
  )
}

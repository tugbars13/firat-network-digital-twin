// Mantıksal ekranın düğüm bileşenleri (React Flow özel düğümleri). memo: yalnız kendi verisi değişince yeniden çizilir
// (733 cihazda performans, ADR-027 K7). Grup aç/kapa ve AP sayacı eylemleri bağlamdan gelir; düğüm verisi saf kalır.
import { createContext, memo, useContext } from 'react'
import { Handle, Position } from '@xyflow/react'
import s from './Mantiksal.module.css'

export const MantiksalEylem = createContext({
  grupDegistir: () => {}, apDegistir: () => {}, yazilabilir: false, ucUzerinde: () => {}, ucAyrildi: () => {},
})

const KISA_TUR = { CORE: 'Çekirdek', DISTRIBUTION: 'Dağıtım', ACCESS: 'Erişim', SERVER_SWITCH: 'Sunucu', AP: 'AP' }
const YONLER = [['ust', Position.Top], ['alt', Position.Bottom], ['sol', Position.Left], ['sag', Position.Right]]

// Her kenarda bir çıkış (-c) ve bir giriş (-g) ucu; kenarların hangi yandan bağlanacağını yerleşim seçer.
// baglanabilir: yalnız cihaz düğümlerinde ve yazılabilir depoda (P3). Uçlar normalde görünmez; cihazın üzerine
// gelince belirir, oradan sürükleyerek kablo çekilir (ConnectionMode.Loose: her uç başlangıç ya da bitiş olabilir).
// Uca gelince (kod verilmişse) Tuval adaylar ucuna sorar: kaynak doluysa nedeni ("Boş port yok (1/1 dolu)") gösterir.
function Uclar({ baglanabilir = false, kod }) {
  const { ucUzerinde, ucAyrildi } = useContext(MantiksalEylem)
  const sinif = `${s.uc} ${baglanabilir ? s.ucAcik : ''}`
  const fare = baglanabilir && kod ? { onPointerEnter: () => ucUzerinde(kod), onPointerLeave: () => ucAyrildi(kod) } : {}
  return YONLER.map(([ad, yon]) => [
    <Handle key={`${ad}-c`} id={`${ad}-c`} type="source" position={yon} className={sinif} isConnectable={baglanabilir} {...fare} />,
    <Handle key={`${ad}-g`} id={`${ad}-g`} type="target" position={yon} className={sinif} isConnectable={baglanabilir} {...fare} />,
  ])
}

export const CihazDugumu = memo(function CihazDugumu({ data, selected }) {
  const { yazilabilir } = useContext(MantiksalEylem)
  const ap = data.tur === 'AP'
  return (
    <div className={`${s.cihaz} ${ap ? s.apCihaz : ''} ${s[`tur_${data.tur}`] ?? ''} ${data.spof ? s.spof : ''} ${selected ? s.secili : ''}`}
      title={`${data.kod}${data.ad ? ` · ${data.ad}` : ''}${data.spof ? ' · tek hata noktası (SPOF)' : ''}`}>
      <Uclar baglanabilir={yazilabilir} kod={data.kod} />
      <code className={s.kod}>{data.kod}</code>
      {!ap && <span className={s.alt}>{KISA_TUR[data.tur] ?? data.tur}{data.kat != null ? ` · kat ${data.kat}` : ''}</span>}
    </div>
  )
})

export const GrupDugumu = memo(function GrupDugumu({ data, selected }) {
  const { grupDegistir } = useContext(MantiksalEylem)
  const rozetler = (
    <span className={s.rozetler}>
      {data.spofSayisi > 0 && <span className={`${s.rozet} ${s.rozetHata}`} title="Tek hata noktası olan cihaz sayısı">{data.spofSayisi} SPOF</span>}
      {data.asim && <span className={`${s.rozet} ${s.rozetUyari}`} title="Aktif-pasif aşırı abonelik 20:1'i aşıyor">20:1</span>}
    </span>
  )
  return (
    <div className={`${s.grup} ${data.acik ? s.grupAcik : ''} ${selected ? s.secili : ''}`}>
      <Uclar />
      <div className={s.grupBaslik}>
        <button className={`${s.ac} nodrag`} onClick={(e) => { e.stopPropagation(); grupDegistir(data.bina) }}
          aria-expanded={data.acik} aria-label={`${data.bina} binasını ${data.acik ? 'kapat' : 'aç'}`}>
          {data.acik ? '▾' : '▸'}
        </button>
        <code className={s.grupKod}>{data.bina}</code>
        {data.acik && rozetler}
      </div>
      {!data.acik && (
        <div className={s.grupGovde}>
          <span className={s.grupAd} title={data.ad}>{data.ad}</span>
          <span className={s.alt}>
            {data.switchSayisi + data.apSayisi === 0 ? 'boş bina' : `${data.switchSayisi} switch · ${data.apSayisi} AP`}
          </span>
          {rozetler}
        </div>
      )}
    </div>
  )
})

export const ApSayacDugumu = memo(function ApSayacDugumu({ data }) {
  const { apDegistir } = useContext(MantiksalEylem)
  return (
    <button className={`${s.apSayac} nodrag ${data.spofSayisi ? s.spof : ''}`} onClick={(e) => { e.stopPropagation(); apDegistir(data.anahtar) }}
      aria-label={`${data.sayi} AP'yi göster`} title="AP'leri tek tek göster">
      <Uclar />
      {data.sayi} AP ▸
    </button>
  )
})

export const DUGUM_TURLERI = { cihaz: CihazDugumu, grup: GrupDugumu, apSayac: ApSayacDugumu }

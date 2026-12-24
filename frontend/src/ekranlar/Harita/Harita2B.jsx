import { useEffect, useMemo, useRef, useState } from 'react'
import L from 'leaflet'
import '../gorunum.css'
import { MapContainer, TileLayer, CircleMarker, Marker, Polygon, Polyline, Tooltip, useMap, useMapEvents } from 'react-leaflet'
import { DURUM_RENK, ETKISIZ_RENK, KAPSAM_DISI_KENAR, KAPSAM_DISI_RENK } from '../../tasarim/renkler.js'
import { overtureAtifMetni } from '../../alan/harita_sekli.js'
import { adsizMi, binaEtiketi } from '../../alan/bina_adi.js'
import { kapsamdaMi } from '../../alan/ag_kapsami.js'
import { konum, zeminTercihiOku, zeminTercihiYaz } from '../../alan/harita_duzenleme.js'
import { geometriPoligonlari } from '../../alan/harita_sekli.js'

// Zemin (K14, 7 Aralık): varsayılan karosuz koyu zemin. OSM karosu isteğe bağlı bir katmandır; CSS filtresiyle
// koyulaştırılır (gorunum.css: .osm-koyu) ve açıkken atıf görünür. Google Maps verisi kullanılmaz.
// Neden varsayılan kapalı? Karo dış sunucudan gelir (OSM karo kullanım kuralları); ağ şeması için zemin şart değil.
const OSM_KARO = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
const OSM_ATIF = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> katkıcıları'
// Şekilsiz bina (API'den eklenen; 3B'de kutu) işareti: kesikli halka
const SEKILSIZ_RENK = '#A78BFA'
// Eşleşme onayında sorulan bina: hiçbir durum renginde olmayan parlak pembe
const ADAY_RENK = '#F472B6'
// Kampüs sınırı (ADR-034): yeşil çizgi. Durum yeşilinden (#34D399, bina dolgusu) ayrı, daha koyu bir ton: sınır binayla karışmasın
const SINIR_RENK = '#22C55E'
// Koyu zemin renkleri (P5; açık karo için seçilen #2F4B7C ve #111 koyu zeminde kayboluyordu). Binalar arası hatlar
// tek modlu fiberdir: Mantıksal'daki kablo dili gibi mavi (tasarim/degiskenler.css --vurgu); bina hattı gri.
const HAT_RENK = { cekirdek: '#38BDF8', bina: '#8B9BB8', secili: '#E6EDF7', kenar: '#0B1220' }
// Taşınan binanın sürüklenebilir işareti (Leaflet DivIcon: görünüm CSS'te, .tasima-isaret)
const TASIMA_IKONU = L.divIcon({ className: 'tasima-isaret', iconSize: [26, 26] })

// Taşınan binanın sürüklenebilir işareti. Konum dizisi DEĞERLERE göre sabitlenir (useMemo): react-leaflet konumu nesne
// kimliğiyle karşılaştırır; her çizimde yeni dizi verilseydi, sürükleme sürerken gelen herhangi bir yeniden çizim (bildirimin
// kapanması, sorgu yenilenmesi) setLatLng ile işareti eski yerine geri sıçratırdı ve dragend eski konumu bildirirdi
// (8 Aralık, e2e'de ~%20 görülen hata; tanı: Kaydet anında "oynadı" ama konum = binanın eski konumu).
function TasimaIsareti({ tasima, ad, onSurukle }) {
  const { enlem, boylam } = tasima.yer
  const yer = useMemo(() => [enlem, boylam], [enlem, boylam])
  return (
    <Marker position={yer} icon={TASIMA_IKONU} draggable autoPan
      eventHandlers={{ dragend: (e) => onSurukle(konum(e.target.getLatLng())) }}>
      <Tooltip direction="top" offset={[0, -14]} permanent className="etiket">{ad}</Tooltip>
    </Marker>
  )
}

// Overture atfı (ADR-035; ODbL): şekillerden biri Overture'dan geliyorsa sürüm ve kaynak veri setleriyle görünür.
function Atif({ metin }) {
  const map = useMap()
  useEffect(() => {
    if (!metin || !map.attributionControl) return undefined
    map.attributionControl.addAttribution(metin)
    return () => map.attributionControl.removeAttribution(metin)
  }, [metin, map])
  return null
}

// OSM atfı (ODbL): bina şekli ya da sınır OSM'den geliyorsa OSM zemini kapalıyken de görünür. Leaflet atıfları sayaçla tutar;
// zemin açıkken aynı metin bir kez görünür, bileşen kalkınca (kampüs değişti) atıf da kalkar.
function OsmAtfi({ gerekli }) {
  const map = useMap()
  useEffect(() => {
    if (!gerekli || !map.attributionControl) return undefined
    map.attributionControl.addAttribution(OSM_ATIF)
    return () => map.attributionControl.removeAttribution(OSM_ATIF)
  }, [gerekli, map])
  return null
}

// Ekleme modunda haritaya tıklanınca noktayı verir (yalnız mod açıkken dinler)
function TiklamaDinle({ aktif, onTik }) {
  useMapEvents({ click: (e) => { if (aktif) onTik(konum(e.latlng)) } })
  return null
}

// Aynı iki bina arasındaki yedek hat, birincilin üstüne binmesin diye biraz kaydırılır
function kaydir([a, b], miktar) {
  const dy = b[0] - a[0], dx = b[1] - a[1]
  const n = Math.hypot(dx, dy) || 1
  const oy = (-dx / n) * miktar, ox = (dy / n) * miktar
  return [[a[0] + oy, a[1] + ox], [b[0] + oy, b[1] + ox]]
}

// Harita açılınca bütün binalar ekrana sığacak şekilde yakınlaşır. Yalnız BİR kez (bina listesi ilk geldiğinde):
// P5'ten beri her yazma listeyi yeniler; her seferinde yeniden sığdırmak, bina ekleyen/taşıyan kullanıcının baktığı
// yeri değiştirir (ve animasyon sürerken taşıma işareti tutulamazdı). Kampüs değişince MapContainer yeniden kurulur.
function Sigdir({ binalar }) {
  const map = useMap()
  const sigdi = useRef(false)
  useEffect(() => {
    if (sigdi.current || !binalar.length) return
    map.fitBounds(binalar.map((b) => [b.enlem, b.boylam]), { padding: [40, 40], animate: false })   // animasyon sürerken açılan onay odağı ezilirdi
    sigdi.current = true
  }, [binalar, map])
  return null
}

// Eşleşme onayı (ADR-038): sorulan bina değişince harita ona gider. Aday varsa şeklin tamamı ortada; yoksa eski noktanın
// çevresi. Animasyonsuz: hızlı Enter'larda yarım kalan animasyon üst üste binmesin.
function EslesmeOdagi({ aday, enlem, boylam }) {
  const map = useMap()
  // Alt boşluk büyük: onay kartı aday binanın üstüne gelmesin
  useEffect(() => {
    if (aday) map.fitBounds(L.polygon(aday).getBounds(), { maxZoom: 18, paddingTopLeft: [120, 90], paddingBottomRight: [120, 230], animate: false })
    else map.setView([enlem, boylam], 17, { animate: false })
  }, [aday, enlem, boylam, map])
  return null
}

// merkez: ilk açılış noktası (binaların ortalaması; Sigdir hemen hepsine sığdırır). veriMerkezi: koyu kenarla vurgulanır.
// Harita kutusunun boyutu değişince (yan panel aç/kapa, üst çubuk satır sayısı) Leaflet'e haber verir.
// Neden? Leaflet yalnız pencere boyutunu izler; kutu daralıp genişleyince karolar eksik ya da kayık kalırdı.
function BoyutIzle() {
  const map = useMap()
  useEffect(() => {
    const g = new ResizeObserver(() => map.invalidateSize())
    g.observe(map.getContainer())
    return () => g.disconnect()
  }, [map])
  return null
}

// Simülasyon (P4): simAktif iken etkilenmeyen (ayakta) binalar sönük gri, yedeğe geçenler yeşil + kalın kenar,
// devreye giren yedek hatlar (yedekHatlar, /senaryo yanıtından) yeşil ve kalın. Hesap yok: durum() yanıttan okur.
//
// Düzenleme (P5): duzen = {yazilabilir, ekleModu, tasima: {kod, yer} | null, ekleBasla, noktaSecildi, tasimaSurukle,
// tasimaKaydet, vazgec} (durum GorunumDuzeni'nde). Taşırken yalnız bina noktası sürüklenir; Kaydet'e kadar gerçek veri
// değişmez (eski yer soluk kalır, hatlar yerinde). sekilsiz: şekli olmayan binaların kodları (Set).
export default function Harita2B({ binalar, hatlar, binaYeri, kopan, secili, setSecili, toggleKopan, durum, merkez, veriMerkezi,
  simAktif = false, yedekHatlar = [], sekilsiz = new Set(), sekiller = {}, sinir = null, osmAtif = false, overtureAtif = null,
  duzen = null, eslesme = null, onayKarti = null, onayDugmesi = null }) {
  const [osm, setOsm] = useState(() => zeminTercihiOku(globalThis.localStorage))
  const osmDegistir = () => { zeminTercihiYaz(globalThis.localStorage, !osm); setOsm(!osm) }
  const tasima = duzen?.tasima ?? null
  return (
    <div className={`harita ${duzen?.ekleModu ? 'ekle-modu' : ''}`}>
      <MapContainer center={merkez} zoom={16} scrollWheelZoom style={{ height: '100%', width: '100%' }}>
        {osm && <TileLayer className="osm-koyu" attribution={OSM_ATIF} url={OSM_KARO} maxZoom={19} />}
        <Sigdir binalar={binalar} />
        <BoyutIzle />
        {eslesme && <EslesmeOdagi aday={sekiller[eslesme.adayKod] ?? null} enlem={eslesme.enlem} boylam={eslesme.boylam} />}
        <TiklamaDinle aktif={!!duzen?.ekleModu} onTik={(yer) => duzen.noktaSecildi(yer)} />
        <OsmAtfi gerekli={osmAtif || !!sinir} />
        <Atif metin={overtureAtif ? overtureAtifMetni(overtureAtif) : ''} />
        {sinir && (
          <Polygon positions={geometriPoligonlari(sinir.geometry) ?? []} interactive={false} className="kampus-siniri"
            pathOptions={{ color: SINIR_RENK, weight: 2.5, opacity: 0.9, fill: false }} />
        )}
        {hatlar.map((l) => {
          const k = kopan.includes(l.kod)
          const yedek = l.yedek
          const devrede = yedekHatlar.includes(l.kod)
          const cekirdek = l.tur === 'DIST_CORE'
          const yol = kaydir([binaYeri[l.a], binaYeri[l.b]], yedek ? 0.00008 : 0)
          return (
            <Polyline key={l.kod} positions={yol}
              pathOptions={{
                color: k ? '#D9534F' : devrede ? DURUM_RENK.yedekte : cekirdek ? HAT_RENK.cekirdek : HAT_RENK.bina,
                weight: devrede ? 5 : cekirdek ? 4 : 2.5, opacity: k || devrede ? 0.95 : simAktif ? 0.35 : 0.75,
                dashArray: k ? '2 7' : yedek ? '7 6' : null,
              }}
              eventHandlers={{ click: () => toggleKopan(l.kod) }}>
              <Tooltip sticky>
                <b>{l.kod}</b> · {l.kaynak} → {l.hedef}<br />
                {cekirdek ? 'Dağıtım–çekirdek' : 'Bina hattı'} · {yedek ? 'yedek' : 'birincil'} · {l.hiz_gbps} Gbps
                {l.uzunluk_m ? ` · ~${l.uzunluk_m} m (tahmini)` : ''}<br />
                <i>{k ? 'Tıkla: hattı onar' : 'Tıkla: hattı kopar'}</i>
              </Tooltip>
            </Polyline>
          )
        })}
        {binalar.filter((b) => sekilsiz.has(b.kod)).map((b) => (
          <CircleMarker key={`sekilsiz-${b.kod}`} center={[b.enlem, b.boylam]} radius={Math.min(7 + b.ap / 8, 15) + 6}
            className={`sekilsiz-isaret sekilsiz-${b.kod}`} interactive={false}
            pathOptions={{ color: SEKILSIZ_RENK, weight: 2, dashArray: '4 4', fill: false }} />
        ))}
        {binalar.map((b) => {
          const d = durum(b.kod)
          const etkisiz = (simAktif && d === 'ayakta') || tasima?.kod === b.kod
          const disarida = !kapsamdaMi(b)          // ADR-035: ağ kapsamı dışı → sade gri, analiz rengi yok
          // className oluşturmada verilir (react-leaflet pathOptions'ı setStyle ile uygular, o da sınıfı değiştirmez);
          // bu yüzden key durumla değişir ve işaret yeni sınıfla yeniden kurulur
          // Seçim ve simülasyon renkleri şekle de nokta işaretine de aynı kuralla uygulanır (13 Aralık)
          const stil = {
            color: secili === b.kod ? HAT_RENK.secili : d === 'yedekte' ? DURUM_RENK.yedekte : b.kod === veriMerkezi ? HAT_RENK.cekirdek : HAT_RENK.kenar,
            weight: secili === b.kod ? 3.5 : d === 'yedekte' ? 4 : b.kod === veriMerkezi ? 3 : 1.5,
            fillColor: disarida ? KAPSAM_DISI_RENK : etkisiz ? ETKISIZ_RENK : DURUM_RENK[d],
          }
          if (disarida && secili !== b.kod) { stil.color = KAPSAM_DISI_KENAR; stil.weight = 1 }
          const sinif = `bina-isaret bina-${b.kod} ${disarida ? 'kapsam-disi' : `durum-${etkisiz ? 'etkisiz' : d}`}`
          // Etiket her zaman ad (kod yalnız panelde); adsız yapıda yalnız üzerine gelince (ADR-038)
          const etiketKalici = !adsizMi(b)
          const sekil = sekiller[b.kod]
          const aday = eslesme?.adayKod === b.kod
          if (aday) { stil.color = ADAY_RENK; stil.fillColor = ADAY_RENK; stil.weight = 5 }
          const tikla = () => (eslesme ? eslesme.binaTiklandi(b.kod) : setSecili(b.kod))
          const etiket = binaEtiketi(b)
          if (sekil) {
            // Gerçek (OSM) ya da temsilî taban şekli: binanın bütün parçaları tek çokgen (tek SVG yolu)
            return (
              <Polygon key={`${b.kod}-${d}-${simAktif}-${aday}`} positions={sekil} className={`${sinif} bina-sekli ${aday ? 'eslesme-adayi' : ''}`}
                pathOptions={{ ...stil, fillOpacity: disarida ? 0.55 : etkisiz ? 0.35 : 0.8 }}
                eventHandlers={{ click: tikla }}>
                <Tooltip key={etiketKalici ? 'k' : 'g'} direction="center" permanent={etiketKalici} className="etiket">
                  {etiket ?? b.ad}
                </Tooltip>
              </Polygon>
            )
          }
          return (
            <CircleMarker key={`${b.kod}-${d}-${simAktif}`} center={[b.enlem, b.boylam]}
              radius={Math.min(7 + b.ap / 8, 15)} className={sinif}
              pathOptions={{ ...stil, fillOpacity: etkisiz ? 0.45 : 0.95 }}
              eventHandlers={{ click: tikla }}>
              <Tooltip direction="top" offset={[0, -8]} permanent={etiketKalici} className="etiket">{etiket ?? b.ad}</Tooltip>
            </CircleMarker>
          )
        })}
        {tasima && <TasimaIsareti tasima={tasima} ad={binaEtiketi(binalar.find((b) => b.kod === tasima.kod)) ?? 'Adsız yapı'} onSurukle={duzen.tasimaSurukle} />}
      </MapContainer>
      {onayKarti}
      <div className={`harita-araclari ${onayKarti ? 'onayda' : ''}`}>
        {onayDugmesi}
        {duzen?.yazilabilir && !onayKarti && !duzen.ekleModu && !tasima && (
          <button onClick={duzen.ekleBasla}>+ Bina ekle</button>
        )}
        <button onClick={osmDegistir} aria-pressed={osm} title="OpenStreetMap karolarını koyulaştırılmış olarak göster">
          OSM zemini: {osm ? 'açık' : 'kapalı'}
        </button>
      </div>
      {duzen?.ekleModu && (
        <div className="harita-seridi" role="status">
          <span>Yeni binanın yerine haritada tıklayın</span>
          <button onClick={duzen.vazgec}>Vazgeç</button>
        </div>
      )}
      {tasima && (
        <div className="harita-seridi" role="status">
          <span>
            <b>{tasima.kod}</b> taşınıyor: {tasima.oynadi
              ? <>yeni konum <code data-testid="tasima-konumu">{tasima.yer.enlem.toFixed(5)}, {tasima.yer.boylam.toFixed(5)}</code></>
              : 'işareti sürükleyin'}. Kaydedene kadar veri değişmez.
          </span>
          <button className="birincil" onClick={duzen.tasimaKaydet}>Kaydet</button>
          <button onClick={duzen.vazgec}>Vazgeç</button>
        </div>
      )}
      <div className="lejant">
        <div><span className="nokta" style={{ background: DURUM_RENK.ayakta }} />Ayakta</div>
        <div><span className="nokta" style={{ background: DURUM_RENK.kismi }} />Kısmi</div>
        <div><span className="nokta" style={{ background: DURUM_RENK.cevrimdisi }} />Çevrimdışı</div>
        {simAktif && <div><span className="nokta" style={{ background: DURUM_RENK.yedekte, outline: `2px solid ${DURUM_RENK.yedekte}` }} />Yedeğe geçti</div>}
        {simAktif && <div><span className="nokta" style={{ background: ETKISIZ_RENK }} />Etkilenmedi</div>}
        <div><span className="cizgi kalin" />Dağıtım–çekirdek</div>
        <div><span className="cizgi" />Bina hattı (birincil)</div>
        <div><span className="cizgi kesik" />Yedek hat</div>
        {Object.keys(sekiller).length > 0 && (
          <div><span className="nokta kare" style={{ background: DURUM_RENK.ayakta }} />Bina şekli (tıkla: seç)</div>
        )}
        {sinir && <div><span className="cizgi" style={{ borderTopColor: SINIR_RENK }} />Kampüs sınırı (OSM)</div>}
        {sekilsiz.size > 0 && (
          <div><span className="nokta" style={{ outline: `2px dashed ${SEKILSIZ_RENK}`, outlineOffset: 2 }} />Şekilsiz bina (3B'de kutu)</div>
        )}
      </div>
    </div>
  )
}

// Bina şekillerinin ve kampüs sınırının 2B Harita (Leaflet) biçimine çevrilmesi (13 Aralık, ADR-034). Saf: React ve
// Leaflet yok (harita_sekli.test.js).
//
// Neden? Danışmanın itirazı bina şekilleriydi: 2B Harita binaları yalnız nokta olarak gösteriyordu, şekiller yalnız
// 3B'deydi. Şekil verisi (GET bina-sekilleri) 3B'nin biçimindedir: her bina bir GeoJSON Feature, properties.parcalar
// içinde [boylam, enlem] halkaları (d_poligon; avlu varsa delik). Leaflet ise [enlem, boylam] ister ve bir binanın
// bütün parçaları TEK çokgen (çoklu poligon) olarak çizilirse tek SVG yolu olur: tıklama, seçim ve simülasyon rengi
// bina başına bir kez uygulanır (e2e testleri de 'path.bina-KOD' ile tek öğe bulur).

const latLng = (halka) => halka.map(([boylam, enlem]) => [enlem, boylam])

/**
 * Şekil Feature'ı → Leaflet Polygon konumları: [[dış halka, ...delikler], ...] (parça başına bir poligon).
 * parcalar yoksa geometry'den (Polygon / MultiPolygon) üretilir. Çizilecek bir şey yoksa null.
 * Örnek: haritaPoligonu({properties: {parcalar: [{d_poligon: [[39, 38], [39.1, 38], [39.1, 38.1], [39, 38]]}]}})
 *        → [[[[38, 39], [38, 39.1], [38.1, 39.1], [38, 39]]]]
 */
export function haritaPoligonu(feature) {
  const parcalar = feature?.properties?.parcalar
  if (parcalar?.length) {
    return parcalar.filter((p) => p.d_poligon?.length >= 3)
      .map((p) => [latLng(p.d_poligon), ...(p.delik ?? []).filter((d) => d?.length >= 3).map(latLng)])
  }
  return geometriPoligonlari(feature?.geometry)
}

/** GeoJSON Polygon / MultiPolygon → [[dış, ...delikler], ...] ([enlem, boylam]); başka tür ya da boşsa null. */
export function geometriPoligonlari(geometri) {
  if (!geometri) return null
  if (geometri.type === 'Polygon') return [geometri.coordinates.map(latLng)]
  if (geometri.type === 'MultiPolygon') return geometri.coordinates.map((p) => p.map(latLng))
  return null
}

/** Bir binanın taban alanı, m² (haritaPoligonu çıktısından; delikler çıkarılır). Etiket çakışmasında "büyük bina" ölçüsü. */
export function tabanAlani(poligonlar) {
  const halka = (h) => {
    const en = 111320 * Math.cos((h[0][0] * Math.PI) / 180), boy = 110540
    return Math.abs(h.reduce((t, [y, x], i) => {
      const [y2, x2] = h[(i + 1) % h.length]
      return t + (x - h[0][1]) * (y2 - h[0][0]) - (x2 - h[0][1]) * (y - h[0][0])
    }, 0) / 2) * en * boy
  }
  return (poligonlar ?? []).reduce((t, [dis, ...delik]) => t + halka(dis) - delik.reduce((d, h) => d + halka(h), 0), 0)
}

/** bina-sekilleri yanıtı (FeatureCollection ya da null) → { kod: Leaflet konumları }. Şekilsiz bina listede yoktur. */
export function binaPoligonlari(sekiller) {
  const sonuc = {}
  for (const f of sekiller?.features ?? []) {
    const p = haritaPoligonu(f)
    if (f.properties?.kod && p?.length) sonuc[f.properties.kod] = p
  }
  return sonuc
}

/** Şekillerden en az biri OpenStreetMap'ten (ya da Overture'dan: OSM verisi içerir) mi? Öyleyse haritada OSM atfı
 * her zaman görünür (ODbL). */
export function osmSekliVar(sekiller) {
  return (sekiller?.features ?? []).some((f) => f.properties?.kaynak === 'OpenStreetMap' || f.properties?.overture)
}

/**
 * Overture'dan gelen şekillerin atıf satırı (ADR-035; ODbL): "Overture Maps Foundation (2026-11-18.0)" + kaynak
 * veri setleri. Overture şekli yoksa null. Atıf metni şekilden okunur (properties.atif: backend yazar).
 * Örnek: overtureAtfi({features: [{properties: {overture: 'x', kaynak: 'Microsoft ML Buildings',
 *          atif: '© OpenStreetMap katkıcıları, Overture Maps Foundation (2026-11-18.0); Microsoft …'}}]})
 *        → { surum: '2026-11-18.0', kaynaklar: ['Microsoft ML Buildings'] }
 */
export function overtureAtfi(sekiller) {
  const ov = (sekiller?.features ?? []).filter((f) => f.properties?.overture)
  if (!ov.length) return null
  const surum = ov.map((f) => /\(([0-9][0-9.-]*)\)/.exec(f.properties.atif ?? '')?.[1]).find(Boolean) ?? null
  const kaynaklar = [...new Set(ov.map((f) => f.properties.kaynak).filter(Boolean))].sort()
  return { surum, kaynaklar }
}

/** Atıf metni (2B Leaflet ve 3B lejantı aynı metni kullanır). */
export function overtureAtifMetni(atif) {
  if (!atif) return ''
  return `Overture Maps Foundation${atif.surum ? ` (${atif.surum})` : ''}: ${atif.kaynaklar.join(', ')}; ODbL`
}

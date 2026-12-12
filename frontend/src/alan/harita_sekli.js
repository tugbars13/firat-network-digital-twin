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

/** bina-sekilleri yanıtı (FeatureCollection ya da null) → { kod: Leaflet konumları }. Şekilsiz bina listede yoktur. */
export function binaPoligonlari(sekiller) {
  const sonuc = {}
  for (const f of sekiller?.features ?? []) {
    const p = haritaPoligonu(f)
    if (f.properties?.kod && p?.length) sonuc[f.properties.kod] = p
  }
  return sonuc
}

/** Şekillerden en az biri OpenStreetMap'ten mi? Öyleyse haritada OSM atfı her zaman görünür (ODbL). */
export function osmSekliVar(sekiller) {
  return (sekiller?.features ?? []).some((f) => f.properties?.kaynak === 'OpenStreetMap')
}

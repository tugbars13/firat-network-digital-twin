// Enlem/boylam -> yerel metre dönüşümü. 3B'de orijin veri merkezi binasıdır (yoksa ilk bina).
// Küçük bir alan (kampüs ~1.5 km) için düzlemsel yaklaşım yeterlidir; büyük
// mesafelerde (K9'daki fiber uzunluğu gibi) kuş uçuşu/haversine kullanılır.
const M_PER_DEG_LAT = 111320

export function metrePerDegLon(enlemDerece) {
  return 111320 * Math.cos((enlemDerece * Math.PI) / 180)
}

// Dönüş: [doğu_m, kuzey_m] — merkeze göre
export function enlemBoylamMetre(enlem, boylam, merkez) {
  const dogu = (boylam - merkez.boylam) * metrePerDegLon(merkez.enlem)
  const kuzey = (enlem - merkez.enlem) * M_PER_DEG_LAT
  return [dogu, kuzey]
}

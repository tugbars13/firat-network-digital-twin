// Backend uçları (adresler tek yerde). Her kampüs işi /api/kampusler/{kampus}/... altında (karar 10).
import { istek } from './istemci.js'

const k = (kampus) => `/api/kampusler/${encodeURIComponent(kampus)}`

export const uclar = {
  saglik: () => istek('/api/saglik'),
  kampusler: () => istek('/api/kampusler'),
  binalar: (kampus) => istek(`${k(kampus)}/binalar`),
  cihazlar: (kampus) => istek(`${k(kampus)}/cihazlar`),
  // hepsi=false: yalnız omurga (harita ve 3B bunları çizer); Mantıksal ekran hepsi=true ister (bina içi dahil)
  baglantilar: (kampus, hepsi = false) => istek(`${k(kampus)}/baglantilar${hepsi ? '?hepsi=true' : ''}`),
  // tek cihaz: liste kaydı + model + port doluluğu {kullanilan, kapasite, bos}
  cihazDetay: (kampus, kod) => istek(`${k(kampus)}/cihazlar/${encodeURIComponent(kod)}`),
  binaSekilleri: (kampus) => istek(`${k(kampus)}/bina-sekilleri`),
  uyarilar: (kampus) => istek(`${k(kampus)}/uyarilar`),
  senaryo: (kampus, arizali_cihazlar, kopan_baglantilar) =>
    istek(`${k(kampus)}/senaryo`, { yontem: 'POST', veri: { arizali_cihazlar, kopan_baglantilar } }),
}

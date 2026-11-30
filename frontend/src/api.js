// Backend ile konuşan küçük yardımcılar.
// Her çağrı kampüs kodunu alır: /api/kampusler/{kampus}/... (karar 10). Böylece ikinci örnek
// kampüs (H4) geldiğinde yalnız App.jsx'teki kod değişir, bu dosya değişmez.

// Hata olursa backend'in açıklamasını (ör. 503: "Veritabanına ulaşılamadı ...") mesaja koyar;
// açıklama yoksa (backend hiç çalışmıyorsa) yalnız adres ve durum kodu yazılır.
const hataMesaji = async (r, url) => {
  try {
    const govde = await r.json()
    if (typeof govde.detail === 'string') return govde.detail
  } catch { /* gövde JSON değil */ }
  return `${url}: ${r.status}`
}

const get = async (url) => {
  const r = await fetch(url)
  if (!r.ok) {
    const hata = new Error(await hataMesaji(r, url))
    hata.durum = r.status
    throw hata
  }
  return r.json()
}

const k = (kampus) => `/api/kampusler/${encodeURIComponent(kampus)}`

export const api = {
  binalar: (kampus) => get(`${k(kampus)}/binalar`),
  cihazlar: (kampus) => get(`${k(kampus)}/cihazlar`),
  baglantilar: (kampus) => get(`${k(kampus)}/baglantilar`),
  binaSekilleri: (kampus) => get(`${k(kampus)}/bina-sekilleri`),
  senaryo: (kampus, arizali_cihazlar, kopan_baglantilar) =>
    fetch(`${k(kampus)}/senaryo`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ arizali_cihazlar, kopan_baglantilar }),
    }).then((r) => r.json()),
}

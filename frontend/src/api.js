// Backend ile konuşan küçük yardımcılar
const get = (url) => fetch(url).then((r) => {
  if (!r.ok) throw new Error(`${url}: ${r.status}`)
  return r.json()
})

export const api = {
  binalar: () => get('/api/binalar'),
  cihazlar: () => get('/api/cihazlar'),
  baglantilar: () => get('/api/baglantilar'),
  binaSekilleri: () => get('/api/bina-sekilleri'),
  senaryo: (arizali_cihazlar, kopan_baglantilar) =>
    fetch('/api/senaryo', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ arizali_cihazlar, kopan_baglantilar }),
    }).then((r) => r.json()),
}

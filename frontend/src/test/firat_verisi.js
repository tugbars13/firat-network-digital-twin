// Testler için Fırat örnek kampüsünün sentetik verisi (data/*.csv), API yanıtındaki biçimde.
// Neden backend'i çağırmadan? Frontend testleri Docker ve uvicorn olmadan, hızlı çalışmalı. Burada yalnız
// türetme fonksiyonlarının kullandığı alanlar çevrilir (adlar ADR-025'teki yanıt adlarıyla aynı).
import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'

// Vitest frontend/ klasöründen çalışır; veri bir üst klasörde
const VERI = resolve(process.cwd(), '../data') + '/'

// Tırnaklı alanları ("A, B") destekleyen küçük CSV okuyucu
function satirlar(dosya) {
  const metin = readFileSync(VERI + dosya, 'utf8').trim().split('\n')
  const bol = (s) => {
    const alanlar = []; let alan = ''; let tirnak = false
    for (const c of s) {
      if (c === '"') tirnak = !tirnak
      else if (c === ',' && !tirnak) { alanlar.push(alan); alan = '' }
      else alan += c
    }
    alanlar.push(alan)
    return alanlar
  }
  const basliklar = bol(metin[0])
  return metin.slice(1).map((s) => Object.fromEntries(bol(s).map((v, i) => [basliklar[i], v])))
}

export const binalar = satirlar('topoloji.csv').map((b) => ({
  kod: b.kod, ad: b.ad, tur: b.tur, bolge: b.bolge, enlem: Number(b.enlem), boylam: Number(b.boylam),
}))
export const cihazlar = satirlar('devices.csv').map((d) => ({
  kod: d.device_id, tur: d.device_type, bina: d.building_id, bolge: d.region, kat: d.floor === '' ? null : Number(d.floor),
}))
export const baglantilar = satirlar('links.csv').map((l) => ({
  kod: l.link_id, kaynak: l.source_device, hedef: l.target_device, tur: l.link_type,
  hiz_gbps: Number(l.bandwidth_gbps), yedek: l.primary_or_backup === 'BACKUP',   // API yanıtındaki gibi tipli (ADR-025)
}))

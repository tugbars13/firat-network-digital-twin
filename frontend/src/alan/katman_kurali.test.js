// Backend'deki katman kuralının frontend karşılığı (ADR-026): alan/ saf kalır.
// alan/ dosyaları React'i, API katmanını ya da ekranları import etmez; böylece birim test edilebilir ve
// iş kuralları görünümden bağımsız kalır.
import { readdirSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { expect, it } from 'vitest'

const ALAN = resolve(process.cwd(), 'src/alan')

it('alan/ dosyaları react, api, durum, ekranlar ya da bilesenler import etmez', () => {
  const dosyalar = readdirSync(ALAN).filter((f) => f.endsWith('.js') && !f.endsWith('.test.js'))
  expect(dosyalar.length).toBeGreaterThan(0)
  for (const f of dosyalar) {
    const importlar = [...readFileSync(resolve(ALAN, f), 'utf8').matchAll(/from\s+['"]([^'"]+)['"]/g)].map((m) => m[1])
    const yasak = importlar.filter((i) => /^react|\/(api|durum|ekranlar|bilesenler)\//.test(i) || i.startsWith('@'))
    expect([f, yasak]).toEqual([f, []])
  }
})

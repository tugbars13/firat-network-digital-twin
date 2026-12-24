import { expect, it } from 'vitest'
import { adayGerekcesi, ilerlemeMetni, siradaki, tusKarari } from './bina_eslesme.js'

it('sıradaki: ilk bekleyen; hepsi bittiyse null', () => {
  const l = [{ kod: 'A', durum: 'eslesti' }, { kod: 'B', durum: 'emin_degil' }, { kod: 'C', durum: 'bekliyor' }]
  expect(siradaki(l).kod).toBe('C')
  expect(siradaki(l.slice(0, 2))).toBeNull()
  expect(ilerlemeMetni({ karar_verilen: 8, toplam: 20 })).toBe('8 / 20')
})

it('gerekçe: ad ya da konum', () => {
  expect(adayGerekcesi({ neden: 'ad', ad: 'Kütüphane' })).toBe('Haritadaki adı: “Kütüphane”')
  expect(adayGerekcesi({ neden: 'konum', ad: 'Adsız yapı', mesafe_m: 15 })).toBe('Yalnız konuma göre öneri: eski konuma 15 m')
  expect(adayGerekcesi({ neden: 'konum', ad: 'X', mesafe_m: 0 })).toContain('içinde')
})

it('tuşlar: Enter evet, Backspace hayır; basılı tutma, düğme odağı ve adaysız soru yok sayılır', () => {
  expect(tusKarari({ key: 'Enter' }, true)).toBe('evet')
  expect(tusKarari({ key: 'Backspace' }, true)).toBe('hayir')
  expect(tusKarari({ key: 'a' }, true)).toBeNull()
  expect(tusKarari({ key: 'Enter', repeat: true }, true)).toBeNull()
  expect(tusKarari({ key: 'Enter', target: { tagName: 'BUTTON' } }, true)).toBeNull()
  expect(tusKarari({ key: 'Enter' }, false)).toBeNull()
})

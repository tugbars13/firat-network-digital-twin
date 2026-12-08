// Proje kuralı (8 Aralık): düzenleme yalnız 2B'de, 3B görüntüleme. 3B'de yazma düğmesi yok, "Harita'da düzenle" bağlantısı var.
import { render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { expect, it, vi } from 'vitest'
import BinaPaneli from './BinaPaneli.jsx'

vi.mock('../durum/Simulasyon.jsx', () => ({
  useSimulasyon: () => ({ sonuc: null, arizali: [], kopan: [], binaDurumu: () => 'ayakta',
    cihazDegistir: () => {}, hatDegistir: () => {}, sifirla: () => {}, senaryoUygula: () => {} }),
}))

const BINALAR = [{ kod: 'SPR', ad: 'Spor salonu', bolge: 'Orta', kat: 2, kullanici: 150, ap: 0, switch: 0, yedek_hat: false }]

const CIHAZLAR = [{ kod: 'SPR-AS01', bina: 'SPR', tur: 'ACCESS', kat: 1 }]

function ciz(gorunum, yazilabilir = true) {
  return render(
    <MemoryRouter initialEntries={[`/firat-deneme/${gorunum === '3B' ? '3b' : 'harita'}`]}>
      <Routes><Route path="/:kampus/:sekme" element={
        <BinaPaneli binalar={BINALAR} cihazlar={CIHAZLAR} gorunum={gorunum} secili="SPR" yazilabilir={yazilabilir} />} />
      </Routes>
    </MemoryRouter>)
}

it("2B: Düzenle, Taşı, Sil var; bağlantı yok", () => {
  ciz('2B')
  ;['Düzenle', 'Taşı', 'Sil'].forEach((ad) => expect(screen.getByRole('button', { name: ad })).toBeInTheDocument())
  expect(screen.queryByRole('link', { name: "Harita'da düzenle" })).not.toBeInTheDocument()
})

it("3B: yazma düğmesi yok; aynı seçimle Harita'yı açan bağlantı var; simülasyon düğmeleri kalır", () => {
  ciz('3B')
  ;['Düzenle', 'Taşı', 'Sil'].forEach((ad) => expect(screen.queryByRole('button', { name: ad })).not.toBeInTheDocument())
  expect(screen.getByRole('link', { name: "Harita'da düzenle" })).toHaveAttribute('href', '/firat-deneme/harita?secili=SPR')
  expect(screen.getByRole('button', { name: 'Arızalı yap' })).toBeInTheDocument()   // simülasyon (yazma değil) kalır
})

it('yazılamıyorsa (korunan kampüs, simülasyon) ne düğme ne bağlantı', () => {
  ciz('3B', false)
  expect(screen.queryByRole('link', { name: "Harita'da düzenle" })).not.toBeInTheDocument()
  ciz('2B', false)
  expect(screen.queryByRole('button', { name: 'Düzenle' })).not.toBeInTheDocument()
})

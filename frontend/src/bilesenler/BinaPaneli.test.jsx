// Proje kuralı (8 Aralık): düzenleme yalnız 2B'de, 3B görüntüleme. 3B'de yazma düğmesi yok, "Harita'da düzenle" bağlantısı var.
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { beforeEach, expect, it, vi } from 'vitest'
import BinaPaneli from './BinaPaneli.jsx'

// Simülasyon durumu test başına değiştirilebilir (hat düğmesinin etiketi kopan/arızalı listesine bağlı)
const simDurumu = vi.hoisted(() => ({ arizali: [], kopan: [], hatDegistir: null, senaryoUygula: null }))
vi.mock('../durum/Simulasyon.jsx', () => ({
  useSimulasyon: () => ({ sonuc: null, binaDurumu: () => 'ayakta', cihazDegistir: () => {}, sifirla: () => {}, ...simDurumu }),
}))
beforeEach(() => Object.assign(simDurumu, { arizali: [], kopan: [], hatDegistir: vi.fn(), senaryoUygula: vi.fn() }))

const BINALAR = [{ kod: 'SPR', ad: 'Spor salonu', bolge: 'Orta', kat: 2, kullanici: 150, ap: 0, switch: 0, yedek_hat: false }]

const CIHAZLAR = [{ kod: 'SPR-AS01', bina: 'SPR', tur: 'ACCESS', kat: 1 }]

const HAT = { kod: 'L-0007', tur: 'DIST_CORE', yedek: false, kaynak: 'MUH-DS01', hedef: 'BIDB-CS01', a: 'MUH', b: 'BIDB',
  hiz_gbps: 40, uzunluk_m: 812, kablo_turu: 'OS2 tek modlu fiber' }
const CIHAZLAR_HAZIR = [...CIHAZLAR, { kod: 'MUH-DS01', bina: 'MUH', tur: 'DISTRIBUTION' }, { kod: 'BIDB-CS01', bina: 'BIDB', tur: 'CORE' }]

function cizHat(seciliHat = HAT, cihazlar = CIHAZLAR) {
  return render(
    <MemoryRouter initialEntries={['/firat/3b']}>
      <Routes><Route path="/:kampus/:sekme" element={
        <BinaPaneli binalar={BINALAR} cihazlar={cihazlar} gorunum="3B" secili={null} seciliHat={seciliHat} />} />
      </Routes>
    </MemoryRouter>)
}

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

// 14 Aralık: 3B'de hatta tıklamak yalnız seçer; simülasyonu paneldeki düğme başlatır (Mantıksal P4 ile aynı dil)
it('3B seçili hat: bilgi gösterilir, simülasyonu yalnız "Arıza simüle et" düğmesi başlatır', () => {
  cizHat()
  expect(screen.getByRole('region', { name: 'Seçili hat' })).toHaveTextContent('L-0007')
  expect(screen.getByText('MUH-DS01')).toBeInTheDocument()
  expect(simDurumu.hatDegistir).not.toHaveBeenCalled()          // seçmek simülasyon başlatmaz
  fireEvent.click(screen.getByRole('button', { name: 'Arıza simüle et' }))
  expect(simDurumu.hatDegistir).toHaveBeenCalledWith('L-0007')
})

it('simülasyon açıksa "Arızaya ekle", hat kopuksa "Kabloyu onar"', () => {
  simDurumu.arizali = ['TEK-DS01']
  const { unmount } = cizHat()
  expect(screen.getByRole('button', { name: 'Arızaya ekle' })).toBeInTheDocument()
  unmount()
  simDurumu.kopan = ['L-0007']
  cizHat()
  fireEvent.click(screen.getByRole('button', { name: 'Kabloyu onar' }))
  expect(simDurumu.hatDegistir).toHaveBeenCalledWith('L-0007')
})

it('hat seçili değilse hat bölümü yok; hazır senaryo düğmeleri eskisi gibi çalışır', () => {
  cizHat(null, CIHAZLAR_HAZIR)
  expect(screen.queryByRole('region', { name: 'Seçili hat' })).not.toBeInTheDocument()
  expect(screen.getByText(/hatta tıklayarak seç/)).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: /MUH-DS01\) arızası/ }))
  expect(simDurumu.senaryoUygula).toHaveBeenCalledTimes(1)
})

it('adsız yapı (ADR-038): başlık "Adsız yapı", sistem kodu küçük yazılır, Kod satırı yok', () => {
  render(
    <MemoryRouter initialEntries={['/firat-osm/harita']}>
      <Routes><Route path="/:kampus/:sekme" element={
        <BinaPaneli binalar={[{ ...BINALAR[0], kod: 'B012', ad: 'Adsız yapı', ad_kaynagi: 'varsayılan' }]} cihazlar={[]} gorunum="2B" secili="B012" />} />
      </Routes>
    </MemoryRouter>)
  expect(screen.getByRole('heading', { name: 'Adsız yapı' })).toBeInTheDocument()
  expect(screen.getByText('sistem kodu B012')).toBeInTheDocument()
  expect(screen.queryByText('Kod')).not.toBeInTheDocument()
})

it('konut binasında ağ bölümü yazar (ADR-044 ek 1), diğerlerinde satır yok', () => {
  const paneli = (bina) => (
    <MemoryRouter initialEntries={['/firat-osm/harita']}>
      <Routes><Route path="/:kampus/:sekme" element={<BinaPaneli binalar={[bina]} cihazlar={[]} gorunum="2B" secili="SPR" />} /></Routes>
    </MemoryRouter>)
  const { rerender } = render(paneli({ ...BINALAR[0], ag_bolumu: 'Konut ağı (ayrı VLAN)' }))
  expect(screen.getByText('Konut ağı (ayrı VLAN)')).toBeInTheDocument()
  rerender(paneli({ ...BINALAR[0], ag_bolumu: null }))
  expect(screen.queryByText('Ağ bölümü')).not.toBeInTheDocument()
})

it('3B: "Fiziksel güzergahı göster" açar/kapar; güzergâh hesaplanmamışsa kapalı; hattı olmayan binada yok', () => {
  const degistir = vi.fn()
  const paneli = (fiziksel) => (
    <MemoryRouter initialEntries={['/firat-osm/3b']}>
      <Routes><Route path="/:kampus/:sekme" element={
        <BinaPaneli binalar={BINALAR} cihazlar={CIHAZLAR} gorunum="3B" secili="SPR" fiziksel={fiziksel} />} /></Routes>
    </MemoryRouter>)
  const { rerender } = render(paneli({ acik: false, varMi: true, degistir }))
  fireEvent.click(screen.getByRole('button', { name: 'Fiziksel güzergahı göster' }))
  expect(degistir).toHaveBeenCalledOnce()
  rerender(paneli({ acik: true, varMi: true, degistir }))
  expect(screen.getByRole('button', { name: 'Fiziksel güzergahı gizle' })).toHaveAttribute('aria-pressed', 'true')
  rerender(paneli({ acik: false, varMi: false, degistir }))
  expect(screen.getByRole('button', { name: 'Fiziksel güzergahı göster' })).toBeDisabled()
  rerender(paneli(null))
  expect(screen.queryByRole('button', { name: /Fiziksel güzergahı/ })).not.toBeInTheDocument()
})

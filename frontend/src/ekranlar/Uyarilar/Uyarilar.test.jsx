// Uyarılar ekranı (P6b) bileşen testi: sahte API ile gruplar ve sayılar, ipucu, "Göster" adresi, filtreler, boş durum.
// Simülasyon notu Playwright'ta sınanır (simülasyon Mantıksal'dan başlatılır; e2e/uyarilar.spec.js).
import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { sorguIstemcisiKur } from '../../api/sorgular.js'
import { BildirimSaglayici } from '../../durum/Bildirimler.jsx'
import App from '../../App.jsx'

const OZET = { spof: 2, yedeksiz_bina: 1, asiri_abonelik_20_1: 1, cevrimdisi_bina: 0 }
const UYARILAR = [
  { kural: 'SPOF', kural_adi: 'Tek hata noktası (SPOF)', seviye: 'UYARI', oge: 'MUH-DS01', mesaj: 'MUH-DS01: tek başına arızası ECZ binasını çevrimdışı bırakır (4 AP)', ipucu: 'İkinci bir yol ekleyin.' },
  { kural: 'SPOF', kural_adi: 'Tek hata noktası (SPOF)', seviye: 'UYARI', oge: 'L0100', mesaj: 'L0100 ECZ-AS01–MUH-DS01: tek başına arızası ECZ binasını çevrimdışı bırakır (4 AP)', ipucu: 'İkinci bir yol ekleyin.' },
  { kural: '20:1-asimi', kural_adi: 'Aşırı abonelik 20:1 aşımı', seviye: 'UYARI', oge: 'MUH', mesaj: "MUH: aktif-pasif aşırı abonelik 20:1'i aşıyor", ipucu: 'Kablolu uç sayısını gözden geçirin.' },
]

function sahteApi(uyarilar) {
  const yanitlar = {
    '/api/saglik': { depo: 'csv' },
    '/api/kampusler/firat/uyarilar': { uyarilar, sayilar: {}, ozet: OZET },
    '/api/kampusler/firat/binalar': [{ kod: 'MUH' }, { kod: 'ECZ' }],
    '/api/kampusler/firat/cihazlar': [{ kod: 'MUH-DS01', bina: 'MUH' }, { kod: 'ECZ-AS01', bina: 'ECZ' }],
    '/api/kampusler/firat/baglantilar': [{ kod: 'L0100', kaynak: 'ECZ-AS01', hedef: 'MUH-DS01' }],
    '/api/kampusler/firat/senaryo': { cevrimdisi_binalar: [], kismi_binalar: [], kaybedilen_ap: 0, bina_durumu: {} },
    '/api/kampusler': [{ kod: 'firat', ad: 'Fırat Üniversitesi (örnek kampüs, sentetik veri)', sentetik: true, surum: 1 }],
  }
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    const anahtar = Object.keys(yanitlar).find((k) => String(url).startsWith(k))
    if (!anahtar) return new Response('{"detail":"yok"}', { status: 404 })
    return new Response(JSON.stringify(yanitlar[anahtar]), { status: 200, headers: { 'Content-Type': 'application/json' } })
  }))
}

const ac = () => render(
  <QueryClientProvider client={sorguIstemcisiKur()}>
    <MemoryRouter initialEntries={['/firat/uyarilar']}>
      <BildirimSaglayici><App /></BildirimSaglayici>
    </MemoryRouter>
  </QueryClientProvider>,
)

afterEach(() => vi.unstubAllGlobals())

describe('Uyarılar ekranı', () => {
  it('kurala göre gruplar, başlıkta sayı; en ciddi grup üstte (backend sırası)', async () => {
    sahteApi(UYARILAR)
    ac()
    const spof = await screen.findByRole('region', { name: 'Tek hata noktası (SPOF): 2' })
    expect(within(spof).getByTestId('grup-sayisi')).toHaveTextContent('2')
    expect(screen.getByRole('region', { name: 'Aşırı abonelik 20:1 aşımı: 1' })).toBeInTheDocument()
    expect(screen.getByTestId('uyari-sayimi')).toHaveTextContent('3 uyarı, 2 kural')
  })

  it('"Göster": cihaz ve kablo Mantıksal\'a, bina Harita\'ya seçili gider', async () => {
    sahteApi(UYARILAR)
    ac()
    expect(await screen.findByRole('link', { name: 'MUH-DS01 öğesini göster' })).toHaveAttribute('href', '/firat/mantiksal?secili=MUH-DS01')
    expect(screen.getByRole('link', { name: 'L0100 öğesini göster' })).toHaveAttribute('href', '/firat/mantiksal?secili=L0100')
    expect(screen.getByRole('link', { name: 'MUH öğesini göster' })).toHaveAttribute('href', '/firat/harita?secili=MUH')
  })

  it('"Nasıl düzeltirim?" açılır ve backend\'in ipucunu gösterir', async () => {
    sahteApi(UYARILAR)
    ac()
    const grup = await screen.findByRole('region', { name: 'Aşırı abonelik 20:1 aşımı: 1' })
    const dugme = within(grup).getByRole('button', { name: 'Nasıl düzeltirim?' })
    expect(dugme).toHaveAttribute('aria-expanded', 'false')
    fireEvent.click(dugme)
    expect(dugme).toHaveAttribute('aria-expanded', 'true')
    expect(within(grup).getByText('Kablolu uç sayısını gözden geçirin.')).toBeInTheDocument()
  })

  it('filtreler: bina ve kod araması daraltır; temizle hepsini geri getirir', async () => {
    sahteApi(UYARILAR)
    ac()
    await screen.findByRole('region', { name: 'Tek hata noktası (SPOF): 2' })
    fireEvent.change(screen.getByLabelText('Bina'), { target: { value: 'ECZ' } })
    expect(screen.getAllByTestId('uyari-satiri')).toHaveLength(1)                  // L0100: kaynak cihazı ECZ'de
    expect(screen.getByTestId('uyari-sayimi')).toHaveTextContent('3 uyarıdan 1 tanesi gösteriliyor')
    fireEvent.click(screen.getByRole('button', { name: 'Filtreleri temizle' }))
    fireEvent.change(screen.getByLabelText('Kod ara'), { target: { value: 'muh' } })
    expect(screen.getAllByTestId('uyari-satiri')).toHaveLength(2)                  // MUH-DS01 ve MUH
    fireEvent.change(screen.getByLabelText('Kod ara'), { target: { value: 'yok' } })
    expect(screen.getByText('Filtreye uyan uyarı yok.')).toBeInTheDocument()
  })

  it('uyarı yoksa olumlu boş durum', async () => {
    sahteApi([])
    ac()
    expect(await screen.findByTestId('uyari-yok')).toHaveTextContent('Uyarı yok.')
    expect(screen.queryByRole('search')).toBeNull()
  })
})

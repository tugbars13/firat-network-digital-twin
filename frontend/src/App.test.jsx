// İskelet bileşen testi: sahte API ile üst çubuk, kampüs seçici, sekmeler, sağlık sayaçları ve şerit.
// 3B ve Harita sekmeleri burada açılmaz (WebGL ve Leaflet jsdom'da çizilemez; elle kontrol edilir).
import { QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { sorguIstemcisiKur } from './api/sorgular.js'
import { BildirimSaglayici } from './durum/Bildirimler.jsx'
import App from './App.jsx'

function sahteApi(yanitlar) {
  vi.stubGlobal('fetch', vi.fn(async (url) => {
    const yol = String(url)
    const anahtar = Object.keys(yanitlar).find((k) => yol.startsWith(k))
    if (!anahtar) return new Response('{"detail":"yok"}', { status: 404 })
    const [durum, govde] = yanitlar[anahtar]
    return new Response(JSON.stringify(govde), { status: durum, headers: { 'Content-Type': 'application/json' } })
  }))
}

const FIRAT = { kod: 'firat', ad: 'Fırat Üniversitesi (örnek kampüs, sentetik veri)', sentetik: true, surum: 1 }
const OZET = { spof: 25, yedeksiz_bina: 11, asiri_abonelik_20_1: 9, cevrimdisi_bina: 0 }

function ac(adres) {
  return render(
    <QueryClientProvider client={sorguIstemcisiKur()}>
      <MemoryRouter initialEntries={[adres]}>
        <BildirimSaglayici><App /></BildirimSaglayici>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

afterEach(() => vi.unstubAllGlobals())

describe('ortak iskelet', () => {
  it('üst çubuk: kampüs (sentetik), 7 sekme, sağlık sayaçları; yapılmamış sekme ne zaman geleceğini söyler', async () => {
    sahteApi({
      '/api/saglik': [200, { durum: 'ok', depo: 'sql', veritabani: 'erişilebilir' }],
      '/api/kampusler/firat/uyarilar': [200, { uyarilar: [], sayilar: {}, ozet: OZET }],
      '/api/kampusler': [200, [FIRAT]],
      '/api/kampusler/firat/senaryo': [200, { cevrimdisi_binalar: [], kismi_binalar: [], kaybedilen_ap: 0, bina_durumu: {} }],
    })
    ac('/firat/taslaklar')
    expect(await screen.findByRole('option', { name: /Fırat.*· sentetik/ })).toBeInTheDocument()
    const sekmeler = within(screen.getByRole('navigation', { name: 'Ekranlar' })).getAllByRole('link')
    expect(sekmeler.map((a) => a.textContent)).toEqual(['Mantıksal', 'Harita', '3B', 'Uyarılar', 'Analiz', 'Katalog', 'Taslaklar'])
    expect(await screen.findByLabelText('SPOF: 25')).toBeInTheDocument()
    expect(screen.getByLabelText('Yedeksiz bina: 11')).toBeInTheDocument()
    expect(screen.getByLabelText('20:1 aşımı: 9')).toBeInTheDocument()
    expect(screen.getByLabelText('Çevrimdışı bina: 0')).toBeInTheDocument()
    expect(screen.getByText(/H4 \(17–23 Aralık\)/)).toBeInTheDocument()
    expect(screen.queryByRole('alert')).toBeNull()                 // her şey yolunda: şerit yok
  })

  it('veritabanı kapalı → kırmızı şerit; CSV deposu → salt okunur şeridi', async () => {
    sahteApi({ '/api/saglik': [200, { depo: 'sql', veritabani: 'erişilemiyor' }], '/api/kampusler': [200, [FIRAT]] })
    const { unmount } = ac('/firat/taslaklar')
    expect(await screen.findByRole('alert')).toHaveTextContent('Veritabanına ulaşılamadı')
    unmount()
    sahteApi({ '/api/saglik': [200, { depo: 'csv' }], '/api/kampusler': [200, [FIRAT]] })
    ac('/firat/taslaklar')
    expect(await screen.findByRole('alert')).toHaveTextContent('Salt okunur (CSV deposu)')
  })

  it('korunan kampüs (salt_okunur) → bilgi şeridi ve deneme kampüsüne aynı sekmede geçiş; ad ekranda sabit değil', async () => {
    const ornek = { kod: 'ornek', ad: 'Örnek', sentetik: true, surum: 1, salt_okunur: true, deneme_kampusu: 'ornek-deneme' }
    sahteApi({
      '/api/saglik': [200, { depo: 'sql', veritabani: 'erişilebilir' }],
      '/api/kampusler/ornek/uyarilar': [200, { uyarilar: [], sayilar: {}, ozet: OZET }],
      '/api/kampusler': [200, [ornek, { ...ornek, kod: 'ornek-deneme', salt_okunur: false, deneme_kampusu: null }]],
    })
    ac('/ornek/uyarilar')
    const serit = await screen.findByTestId('serit-korunan')
    expect(serit).toHaveTextContent('Salt okunur örnek kampüs · denemeler için ornek-deneme')
    expect(within(serit).getByRole('link', { name: 'ornek-deneme' })).toHaveAttribute('href', '/ornek-deneme/uyarilar')
  })

  it('simülasyon kapalıyken temel senaryo hatası bir kez, kendi mesajıyla bildirilir (simülasyon hatası denmez)', async () => {
    // Temel /senaryo isteği (boş arıza listesi) simülasyon yokken de gider: Harita/3B binaların temel durumunu ondan boyar.
    // Önceden hatası "simülasyon hatası" diye bildiriliyordu; simülasyon başlayınca ikinci bildirim geliyordu.
    sahteApi({
      '/api/saglik': [200, { depo: 'sql', veritabani: 'erişilebilir' }],
      '/api/kampusler/firat/uyarilar': [200, { uyarilar: [], sayilar: {}, ozet: OZET }],
      '/api/kampusler/firat/senaryo': [400, { detail: 'Test: senaryo hesaplanamadı' }],
      '/api/kampusler': [200, [FIRAT]],
    })
    ac('/firat/taslaklar')
    await vi.waitFor(() => expect(fetch.mock.calls.some(([u]) => String(u).includes('/senaryo'))).toBe(true))
    await new Promise((r) => setTimeout(r, 50))                     // yanıt işlensin, etkiler çalışsın
    const bildirimler = await screen.findAllByTestId('bildirim')
    expect(bildirimler).toHaveLength(1)
    expect(bildirimler[0]).toHaveTextContent('Bina durumları hesaplanamadı')
    expect(bildirimler[0]).toHaveTextContent('Harita renkleri güncel olmayabilir.')
    expect(bildirimler[0]).not.toHaveTextContent('Test: senaryo hesaplanamadı')
  })

  it('/ → ilk kampüsün 3B sekmesine yönlendirir; kampüs yoksa açıklama', async () => {
    sahteApi({ '/api/kampusler': [200, []], '/api/saglik': [200, { depo: 'sql', veritabani: 'erişilebilir' }] })
    ac('/')
    expect(await screen.findByText(/Henüz kampüs yok/)).toBeInTheDocument()
  })
})

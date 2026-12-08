// Analiz panosu (P8b) bileşen testi, sahte API ile: kartlar /uyarilar → ozet'ten; çubuklar backend sırasıyla, aşan
// çubuk işaretli ("⚠ … aşım", renk tek başına değil); eşik etiketi; üzerine gelince ad + oran; hesaplanamayan notu;
// N-1 tablosu backend sırasıyla. Çubuğa tıklama (Harita) ve "Simülasyonda aç" (Mantıksal) Playwright'ta: e2e/analiz.spec.js.
import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { sorguIstemcisiKur } from '../../api/sorgular.js'
import { BildirimSaglayici } from '../../durum/Bildirimler.jsx'
import App from '../../App.jsx'

const KAPASITE = {
  esik: 20, esik_dayanagi: 'Florwick & Whiteaker (2013, Cisco) tasarım ilkesi; eşik olarak uygulanması tasarım varsayımı', hat_gbps: 10,
  binalar: [
    { bina: 'MUH', ad: 'Mühendislik Fakültesi', oran: 39.4, uc_port_gbps: 394, asim: true, yedek_hat: true },
    { bina: 'SAG', ad: 'Sağlık Bilimleri', oran: 21.5, uc_port_gbps: 215, asim: true, yedek_hat: false },
    { bina: 'AKM', ad: 'Kültür Merkezi', oran: 17.9, uc_port_gbps: 179, asim: false, yedek_hat: false },
  ],
  asan_sayisi: 2, hesaplanamayan: [{ bina: 'BIDB', ad: 'Bilgi İşlem', neden: 'veri merkezi; bina hattı yok' }],
}
const satir = (arizali, tur_adi, kopan, yedek, cihaz, kismi = [], etkisiz = false) => ({ arizali, tur: 'X', tur_adi, bina: 'B', kopan_binalar: kopan,
  kismi_binalar: kismi, yedege_gecen_binalar: yedek, devreye_giren_yedekler: [], erisilemeyen_cihaz: cihaz, kaybedilen_ap: 0, etkisiz })
const YEDEKLILIK = {
  satirlar: [satir('MUH-DS01', 'Dağıtım', ['AKM', 'ECZ'], ['MUH'], 116), satir('BIDB-SS01', 'Sunucu', [], [], 3, ['BIDB']),
    satir('BIDB-CS01', 'Çekirdek', [], [], 0, [], true)],
  siralama: 'kopan bina, erişilemeyen cihaz, kısmi bina, yedeğe geçen bina (çoktan aza); eşitlikte kod',
}

function sahteApi() {
  const yanitlar = {
    '/api/saglik': { depo: 'csv' },
    '/api/kampusler/firat/analiz/kapasite': KAPASITE,
    '/api/kampusler/firat/analiz/yedeklilik': YEDEKLILIK,
    '/api/kampusler/firat/uyarilar': { uyarilar: [], sayilar: {}, ozet: { spof: 25, yedeksiz_bina: 11, asiri_abonelik_20_1: 9, cevrimdisi_bina: 0 } },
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
    <MemoryRouter initialEntries={['/firat/analiz']}>
      <BildirimSaglayici><App /></BildirimSaglayici>
    </MemoryRouter>
  </QueryClientProvider>,
)

afterEach(() => vi.unstubAllGlobals())

describe('Analiz panosu', () => {
  it('4 sonuç kartı /uyarilar özetinden; sıfır olan "iyi" simgesiyle', async () => {
    sahteApi()
    ac()
    const kartlar = within(await screen.findByRole('list', { name: 'Sonuç kartları' }))
    expect(await kartlar.findByLabelText('SPOF: 25')).toHaveTextContent('⚠')
    expect(kartlar.getByLabelText('20:1 aşımı: 9')).toBeInTheDocument()
    expect(kartlar.getByLabelText('Çevrimdışı bina: 0')).toHaveTextContent('✓')
  })

  it('çubuklar backend sırasıyla; aşan çubuk renk dışında da işaretli; eşik etiketi ve hesaplanamayan notu', async () => {
    sahteApi()
    ac()
    const cubuklar = await screen.findAllByTestId('oran-cubugu')
    expect(cubuklar.map((c) => c.getAttribute('aria-label').split(' (')[0])).toEqual(['Mühendislik Fakültesi', 'Sağlık Bilimleri', 'Kültür Merkezi'])
    expect(cubuklar.filter((c) => c.getAttribute('data-asim') === 'true')).toHaveLength(2)
    expect(cubuklar[0]).toHaveTextContent('⚠ 39,4 aşım')
    expect(cubuklar[2]).toHaveTextContent('17,9')
    expect(cubuklar[2]).not.toHaveTextContent('aşım')
    expect(screen.getByTestId('esik-cizgisi')).toHaveTextContent('20:1 · tasarım varsayımı')
    expect(screen.getByTestId('hesaplanamayan')).toHaveTextContent('Hesaplanamayan: BIDB (veri merkezi; bina hattı yok).')
  })

  it('üzerine gelince bina adı ve oran görünür; klavye odağında da', async () => {
    sahteApi()
    ac()
    const [muh, , akm] = await screen.findAllByTestId('oran-cubugu')
    fireEvent.mouseEnter(muh)
    expect(screen.getByTestId('grafik-odak')).toHaveTextContent('Mühendislik Fakültesi (MUH): 39,4:1 · eşik aşıldı')
    fireEvent.focus(akm)
    expect(screen.getByTestId('grafik-odak')).toHaveTextContent('Kültür Merkezi (AKM): 17,9:1 · eşiğin altında')
  })

  it('N-1 tablosu backend sırasıyla; switch türü, kopan/kısmi/yedeğe geçen bina, erişilemeyen cihaz, eylem', async () => {
    sahteApi()
    ac()
    const satirlar = await screen.findAllByTestId('n1-satiri')
    expect(satirlar.map((r) => r.querySelector('code').textContent)).toEqual(['MUH-DS01', 'BIDB-SS01', 'BIDB-CS01'])
    expect(satirlar[0]).toHaveTextContent('Dağıtım')
    expect(satirlar[0]).toHaveTextContent('2 AKM, ECZ')
    expect(satirlar[0]).toHaveTextContent('1 MUH')
    expect(satirlar[0]).toHaveTextContent('116')
    expect(satirlar[1]).toHaveTextContent('kısmi: BIDB')
    expect(within(satirlar[0]).getByRole('button', { name: 'MUH-DS01 arızasını simülasyonda aç' })).toBeInTheDocument()
  })

  it('etkisiz satır gizlenmez: soluk ve "✓ etkisiz" metni (karar backend\'in etkisiz alanından)', async () => {
    sahteApi()
    ac()
    const satirlar = await screen.findAllByTestId('n1-satiri')
    expect(satirlar).toHaveLength(3)
    expect(satirlar.map((r) => r.getAttribute('data-etkisiz'))).toEqual(['false', 'false', 'true'])
    expect(satirlar[2]).toHaveTextContent('✓ etkisiz')
    expect(satirlar[2].className).not.toBe('')
    expect(satirlar[0]).not.toHaveTextContent('etkisiz')
    expect(within(satirlar[2]).getByRole('button', { name: /simülasyonda aç/i })).toBeInTheDocument()
  })
})

// Katalog ekranı (P7b) bileşen testi, sahte API ile: türe göre kartlar (port, fiyat "tasarım varsayımı", kullanım sayısı),
// kablo tablosu, "Yeni model" düğmesinin kapalı/açık olması, backend bulgusunun alanın altına yazılması ve başarıdan sonra
// kartın listede görünmesi. Gerçek backend ile aynısı Playwright'ta (e2e/katalog_yazma.spec.js).
import { QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { sorguIstemcisiKur } from '../../api/sorgular.js'
import { BildirimSaglayici } from '../../durum/Bildirimler.jsx'
import App from '../../App.jsx'

const NOT = 'Kasım 2026 tasarım varsayımı'
const model = (ad, tur, kullanim, ek = {}) => ({ model: ad, tur, port_sayisi: 48, port_hizi_gbps: 1, uplink_sayisi: 4,
  uplink_hizi_gbps: 10, birim_fiyat: 45000, para_birimi: 'TRY', fiyat_kaynagi: NOT, genel: true, kullanim, ...ek })
const MODELLER = [
  model('Çekirdek switch 32×40G', 'CORE', 2, { port_sayisi: 32, port_hizi_gbps: 40, uplink_sayisi: 0, uplink_hizi_gbps: null }),
  model('Erişim switch 48×1G + 4×10G', 'ACCESS', 109),
  model('Kablosuz erişim noktası (çift bant)', 'AP', 617, { port_sayisi: 0, uplink_sayisi: 1, uplink_hizi_gbps: 1 }),
]
const KABLOLAR = [{ ad: 'Bakır Cat6 1G', ortam: 'bakır', hiz_gbps: 1, metre_fiyati: 25, sabit_maliyet: 150, azami_uzunluk_m: 100, para_birimi: 'TRY', fiyat_kaynagi: NOT }]

function sahteApi({ yazilabilir = false, post } = {}) {
  const modeller = [...MODELLER]
  const yanitlar = {
    '/api/saglik': yazilabilir ? { depo: 'sql', veritabani: 'erişilebilir' } : { depo: 'csv' },
    '/api/kampusler/firat/katalog/cihazlar': () => modeller,
    '/api/kampusler/firat/katalog/kablolar': KABLOLAR,
    '/api/kampusler/firat/uyarilar': { uyarilar: [], sayilar: {}, ozet: {} },
    '/api/kampusler/firat/senaryo': { cevrimdisi_binalar: [], kismi_binalar: [], kaybedilen_ap: 0, bina_durumu: {} },
    '/api/kampusler': [{ kod: 'firat', ad: 'Fırat Üniversitesi (örnek kampüs, sentetik veri)', sentetik: true, surum: 1, salt_okunur: false }],
  }
  const json = (v, status = 200) => new Response(JSON.stringify(v), { status, headers: { 'Content-Type': 'application/json' } })
  const f = vi.fn(async (url, secenek = {}) => {
    if (secenek.method === 'POST' && String(url).endsWith('/katalog/cihazlar')) {
      const govde = JSON.parse(secenek.body)
      const [status, yanit] = post(govde)
      if (status === 201) modeller.push(yanit.kayit)
      return json(yanit, status)
    }
    const anahtar = Object.keys(yanitlar).find((k) => String(url).startsWith(k))
    if (!anahtar) return json({ detail: 'yok' }, 404)
    const v = yanitlar[anahtar]
    return json(typeof v === 'function' ? v() : v)
  })
  vi.stubGlobal('fetch', f)
  return f
}

const ac = () => render(
  <QueryClientProvider client={sorguIstemcisiKur()}>
    <MemoryRouter initialEntries={['/firat/katalog']}>
      <BildirimSaglayici><App /></BildirimSaglayici>
    </MemoryRouter>
  </QueryClientProvider>,
)

afterEach(() => vi.unstubAllGlobals())

describe('Katalog ekranı', () => {
  it('türe göre kartlar (katman sırası): port, fiyat tasarım varsayımı, kullanım sayısı; kablo tablosu', async () => {
    sahteApi()
    ac()
    const erisim = await screen.findByRole('region', { name: 'Erişim switch: 1 model' })
    const kart = within(erisim).getByRole('listitem', { name: 'Erişim switch 48×1G + 4×10G' })
    expect(kart).toHaveTextContent('48 × 1G + 4 × 10G uplink')
    expect(kart).toHaveTextContent('45.000 TL')
    expect(kart).toHaveTextContent('tasarım varsayımı (Kasım 2026)')
    expect(within(kart).getByTestId('kullanim')).toHaveTextContent(/^109$/)
    expect(screen.getAllByTestId('model-karti').map((k) => k.getAttribute('aria-label'))).toEqual(MODELLER.map((m) => m.model))
    const tablo = screen.getByRole('table')
    expect(within(tablo).getByText('Bakır Cat6 1G')).toBeInTheDocument()
    expect(within(tablo).getByText('100 m')).toBeInTheDocument()
  })

  it('salt okunur (CSV) depoda "Yeni model" kapalı', async () => {
    sahteApi()
    ac()
    expect(await screen.findByRole('button', { name: '+ Yeni model' })).toBeDisabled()
  })

  it('backend bulgusu alanın altına (ipucuyla); düzeltilince kart listede görünür', async () => {
    const post = vi.fn((g) => (g.birim_fiyat < 0
      ? [422, { detail: 'Model geçersiz; katalog değişmedi', hatalar: [{ kural: 'katalog-fiyat', kural_adi: 'Fiyat geçersiz', seviye: 'GECERSIZ',
          oge: g.model, alan: 'birim_fiyat', mesaj: `${g.model}: birim fiyat 0 ya da pozitif olmalı (TL)`, ipucu: 'Birim fiyatı TL olarak girin.' }] }]
      : [201, { kayit: { ...g, uplink_sayisi: g.uplink_sayisi ?? 0, para_birimi: 'TRY', fiyat_kaynagi: NOT, genel: false, kullanim: 0 }, hatalar: [], uyarilar: [], ozet: {} }]))
    sahteApi({ yazilabilir: true, post })
    ac()
    const dugme = await screen.findByRole('button', { name: '+ Yeni model' })
    await waitFor(() => expect(dugme).toBeEnabled())
    fireEvent.click(dugme)
    const form = screen.getByRole('dialog', { name: 'Yeni model' })
    const doldur = (etiket, deger) => fireEvent.change(within(form).getByLabelText(etiket), { target: { value: deger } })
    doldur('Model adı', '24 port erişim switch\'i, 10G uplink')
    doldur('Erişim portu sayısı', '24')
    doldur('Port hızı (Gbps)', '1')
    doldur('Uplink sayısı', '2')
    doldur('Uplink hızı (Gbps)', '10')
    doldur('Birim fiyat (TL)', '-5')
    fireEvent.click(within(form).getByRole('button', { name: 'Ekle' }))

    expect(await within(form).findByTestId('hata-birim_fiyat')).toHaveTextContent(/^birim fiyat 0 ya da pozitif olmalı \(TL\)$/)
    expect(within(form).getByLabelText('Birim fiyat (TL)')).toHaveAttribute('aria-invalid', 'true')
    expect(form).toHaveTextContent('Nasıl düzeltirim? Birim fiyatı TL olarak girin.')
    expect(post).toHaveBeenLastCalledWith({ model: '24 port erişim switch\'i, 10G uplink', tur: 'ACCESS', port_sayisi: 24,
      port_hizi_gbps: 1, uplink_sayisi: 2, uplink_hizi_gbps: 10, birim_fiyat: -5 })

    doldur('Birim fiyat (TL)', '30000')
    fireEvent.click(within(form).getByRole('button', { name: 'Ekle' }))
    await waitFor(() => expect(screen.queryByRole('dialog', { name: 'Yeni model' })).not.toBeInTheDocument())
    const yeni = await screen.findByRole('listitem', { name: '24 port erişim switch\'i, 10G uplink' })
    // başarıda bu formun eski "Geçersiz istek" bildirimi kapanır (durum/yazma.js: form adı)
    const metin = screen.getAllByTestId('bildirim').map((b) => b.textContent).join(' | ')
    expect(metin).toContain('Model eklendi')
    expect(metin).not.toContain('Geçersiz istek')
    expect(yeni).toHaveTextContent('bu kampüse özel')
    expect(within(yeni).getByTestId('kullanim')).toHaveTextContent(/^0$/)
  })
})

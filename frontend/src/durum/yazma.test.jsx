// durum/yazma.js (P7b, 8 Aralık): bir formun eski hata bildirimi o formun başarısında kapanır; aynı formun yeni hatası
// eskisinin yerine geçer; başka formun hatası ve form adı verilmeyen işlerin (sil, rol değiştir) hataları etkilenmez.
// Bütün formlar (bina ekle/düzenle, cihaz ekle/düzenle, katalog modeli) bu tek yoldan geçtiği için aynı davranır.
import { QueryClientProvider } from '@tanstack/react-query'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { describe, expect, it } from 'vitest'
import { ApiHatasi } from '../api/istemci.js'
import { sorguIstemcisiKur } from '../api/sorgular.js'
import BildirimListesi from '../bilesenler/BildirimListesi.jsx'
import { BildirimSaglayici } from './Bildirimler.jsx'
import { OnaySaglayici } from './Onay.jsx'
import { useYazma } from './yazma.js'

const hata = (mesaj) => () => Promise.reject(new ApiHatasi(422, mesaj, { hatalar: [] }))
const basari = () => Promise.resolve({ kayit: {}, hatalar: [], uyarilar: [], ozet: {} })

function Formlar() {
  const yaz = useYazma()
  const dugme = (ad, secenek) => <button type="button" onClick={() => yaz(secenek)}>{ad}</button>
  return (
    <>
      {dugme('A hata 1', { form: 'a', baslik: 'A kaydedildi', istek: hata('A birinci hata') })}
      {dugme('A hata 2', { form: 'a', baslik: 'A kaydedildi', istek: hata('A ikinci hata') })}
      {dugme('A kaydet', { form: 'a', baslik: 'A kaydedildi', istek: basari })}
      {dugme('B hata', { form: 'b', baslik: 'B kaydedildi', istek: hata('B hatası') })}
      {dugme('Formsuz hata', { baslik: 'Silindi', istek: hata('Formsuz hata') })}
      {dugme('Formsuz başarı', { baslik: 'Silindi', istek: basari })}
      <BildirimListesi />
    </>
  )
}

const ac = () => render(
  <QueryClientProvider client={sorguIstemcisiKur()}>
    <MemoryRouter initialEntries={['/firat/katalog']}>
      <BildirimSaglayici><OnaySaglayici>
        <Routes><Route path="/:kampus/:sekme" element={<Formlar />} /></Routes>
      </OnaySaglayici></BildirimSaglayici>
    </MemoryRouter>
  </QueryClientProvider>,
)
const tikla = async (ad) => { await act(async () => { fireEvent.click(screen.getByRole('button', { name: ad })) }) }
const bildirimler = () => screen.queryAllByTestId('bildirim').map((b) => b.textContent)

describe('yazma: formun eski hata bildirimi', () => {
  it('aynı formun yeni hatası eskisinin yerine geçer', async () => {
    ac()
    await tikla('A hata 1')
    await tikla('A hata 2')
    expect(bildirimler()).toHaveLength(1)
    expect(bildirimler()[0]).toContain('A ikinci hata')
  })

  it('başarıda o formun hatası kapanır; başka formun hatası kalır', async () => {
    ac()
    await tikla('A hata 1')
    await tikla('B hata')
    await tikla('A kaydet')
    const metin = bildirimler().join(' | ')
    expect(metin).not.toContain('A birinci hata')
    expect(metin).toContain('B hatası')
    expect(metin).toContain('A kaydedildi')
  })

  it('form adı verilmeyen işin hatası başarıda kapanmaz (eski davranış)', async () => {
    ac()
    await tikla('Formsuz hata')
    await tikla('Formsuz başarı')
    const metin = bildirimler().join(' | ')
    expect(metin).toContain('Formsuz hata')
    expect(metin).toContain('Silindi')
  })
})

import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import CihazFormu from './CihazFormu.jsx'

const MODELLER = [{ model: 'Erişim switch 48×1G + 4×10G' }, { model: 'Erişim switch 24×1G' }]

it('öneriyle dolu açılır, değiştirilen değerle kaydeder; backend alan hatası alanın altında', async () => {
  const kaydet = vi.fn(async () => {})
  const { rerender } = render(<CihazFormu baslik="Cihaz ekle" tur="ACCESS" bina="MUH" kodVar modeller={MODELLER}
    baslangic={{ kod: 'MUH-AS11', ad: 'Erişim switch 11', yonetim_ip: '10.1.3.11', model: MODELLER[0].model }}
    onKaydet={kaydet} onVazgec={() => {}} />)
  expect(screen.getByLabelText('Kod')).toHaveValue('MUH-AS11')
  expect(screen.getByLabelText('Kod')).toHaveFocus()
  // yazarken alan yeniden kurulmamalı (odak ve öğe aynı kalır)
  const kat = screen.getByLabelText('Kat')
  kat.focus()
  fireEvent.change(kat, { target: { value: '2' } })
  expect(screen.getByLabelText('Kat')).toBe(kat)
  expect(kat).toHaveFocus()
  fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
  await waitFor(() => expect(kaydet).toHaveBeenCalledWith(expect.objectContaining({ kod: 'MUH-AS11', kat: '2' })))
  rerender(<CihazFormu baslik="Cihaz ekle" tur="ACCESS" bina="MUH" kodVar modeller={MODELLER} baslangic={{}}
    alanHatalari={{ kat: 'Binanın kat sayısını aşamaz' }} onKaydet={kaydet} onVazgec={() => {}} />)
  expect(screen.getByLabelText('Kat')).toHaveAttribute('aria-invalid', 'true')
  expect(screen.getByText('Binanın kat sayısını aşamaz')).toBeInTheDocument()
})

it('yeniden çizimde aynı değerlerle YENİ baslangic nesnesi gelse de kullanıcının yazdığı korunur', () => {
  const baslangic = () => ({ kod: 'MUH-AS11', ad: 'Erişim switch 11', yonetim_ip: '10.1.3.11', model: MODELLER[0].model })
  const { rerender } = render(<CihazFormu baslik="Cihaz ekle" tur="ACCESS" bina="MUH" kodVar modeller={MODELLER}
    baslangic={baslangic()} onKaydet={() => {}} onVazgec={() => {}} />)
  fireEvent.change(screen.getByLabelText('Ad'), { target: { value: 'Kat 2 switch' } })
  rerender(<CihazFormu baslik="Cihaz ekle" tur="ACCESS" bina="MUH" kodVar modeller={[...MODELLER]}
    baslangic={baslangic()} onKaydet={() => {}} onVazgec={() => {}} />)
  expect(screen.getByLabelText('Ad')).toHaveValue('Kat 2 switch')
})

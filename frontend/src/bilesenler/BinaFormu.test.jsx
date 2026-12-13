import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import BinaFormu from './BinaFormu.jsx'

const TURLER = [{ ad: 'Fakülte', aciklama: '' }, { ad: 'Spor tesisi', aciklama: '' }]
const YER = { enlem: 38.676, boylam: 39.201 }

it('boş açılır (kullanıcı sayısı dahil), konum gösterilir; girilen değerlerle kaydeder', async () => {
  const kaydet = vi.fn(async () => {})
  render(<BinaFormu yer={YER} turler={TURLER} onKaydet={kaydet} onVazgec={() => {}} />)
  expect(screen.getByRole('dialog', { name: 'Bina ekle' })).toBeInTheDocument()
  expect(screen.getByLabelText('Kod')).toHaveFocus()
  expect(screen.getByLabelText('Kullanıcı sayısı')).toHaveValue(null)          // varsayılan boş (8 Aralık kararı)
  expect(screen.getByText('38.67600, 39.20100')).toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Kod'), { target: { value: 'SPR' } })
  fireEvent.change(screen.getByLabelText('Ad'), { target: { value: 'Spor salonu' } })
  fireEvent.change(screen.getByLabelText('Tür'), { target: { value: 'Spor tesisi' } })
  fireEvent.change(screen.getByLabelText('Kat'), { target: { value: '2' } })
  fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
  await waitFor(() => expect(kaydet).toHaveBeenCalledWith({ kod: 'SPR', ad: 'Spor salonu', tur: 'Spor tesisi', kat: '2', kullanici: '', ag_kapsaminda: true }))
})

it('backend alan hataları ilgili alanın altında; Esc vazgeçer', () => {
  const vazgec = vi.fn()
  render(<BinaFormu yer={YER} turler={TURLER} alanHatalari={{ kullanici: 'Zorunlu alan', kod: 'Biçim uygun değil' }}
    onKaydet={() => {}} onVazgec={vazgec} />)
  expect(screen.getByLabelText('Kullanıcı sayısı')).toHaveAttribute('aria-invalid', 'true')
  expect(screen.getByLabelText('Kullanıcı sayısı')).toHaveAccessibleDescription('Zorunlu alan')
  expect(screen.getByText('Biçim uygun değil')).toBeInTheDocument()
  fireEvent.keyDown(window, { key: 'Escape' })
  expect(vazgec).toHaveBeenCalled()
})

it('düzenleme modu: binanın değerleriyle dolu, kod salt okunur, odak Ad alanında', async () => {
  const kaydet = vi.fn(async () => {})
  render(<BinaFormu bina={{ kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: 2, kullanici: 150, enlem: 38.6, boylam: 39.2 }}
    turler={TURLER} onKaydet={kaydet} onVazgec={() => {}} />)
  expect(screen.getByRole('dialog', { name: 'Binayı düzenle' })).toBeInTheDocument()
  expect(screen.getByLabelText('Kod')).toHaveValue('SPR')
  expect(screen.getByLabelText('Kod')).toHaveAttribute('readonly')
  expect(screen.getByLabelText('Ad')).toHaveFocus()
  expect(screen.getByLabelText('Tür')).toHaveValue('Spor tesisi')
  expect(screen.getByLabelText('Kat')).toHaveValue(2)
  expect(screen.getByLabelText('Kullanıcı sayısı')).toHaveValue(150)
  expect(screen.getByText(/Kod değiştirilemez/)).toBeInTheDocument()
  fireEvent.change(screen.getByLabelText('Kat'), { target: { value: '3' } })
  fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
  await waitFor(() => expect(kaydet).toHaveBeenCalledWith({ kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: '3', kullanici: '150', ag_kapsaminda: true }))
})

it('yeniden çizimde aynı değerlerle YENİ bina nesnesi gelse de kullanıcının yazdığı korunur (sorgu yeniden çekilince)', () => {
  // Neden? Form başlangıç değerini useState'in tembel başlatıcısıyla yalnız ilk kurulumda alır; prop'un nesne kimliği
  // değişince sıfırlanmaz (8 Aralık, 3B'deki e2e şüphesi için kanıt)
  const bina = () => ({ kod: 'SPR', ad: 'Spor', tur: 'Spor tesisi', kat: 2, kullanici: 150 })
  const { rerender } = render(<BinaFormu bina={bina()} turler={TURLER} onKaydet={() => {}} onVazgec={() => {}} />)
  fireEvent.change(screen.getByLabelText('Ad'), { target: { value: 'Spor salonu' } })
  fireEvent.change(screen.getByLabelText('Kat'), { target: { value: '3' } })
  rerender(<BinaFormu bina={bina()} turler={[...TURLER]} alanHatalari={{ kullanici: 'Zorunlu alan' }}
    onKaydet={() => {}} onVazgec={() => {}} />)
  expect(screen.getByLabelText('Ad')).toHaveValue('Spor salonu')
  expect(screen.getByLabelText('Kat')).toHaveValue(3)
  expect(screen.getByText('Zorunlu alan')).toBeInTheDocument()                  // yeni prop (hata) yine işlenir
})

it('ağ kapsamı kutusu (ADR-035): kapsam dışı binada boş gelir, işaretlenince kaydedilir', async () => {
  const kaydet = vi.fn()
  render(<BinaFormu bina={{ kod: 'B012', ad: 'Bina 12', tur: 'Belirsiz', kat: 2, kullanici: 0, ag_kapsaminda: false }}
    turler={[{ ad: 'Belirsiz' }]} onKaydet={kaydet} onVazgec={() => {}} />)
  const kutu = screen.getByLabelText(/Ağ kapsamında/)
  expect(kutu.checked).toBe(false)
  fireEvent.click(kutu)
  fireEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
  await waitFor(() => expect(kaydet).toHaveBeenCalledWith(expect.objectContaining({ ag_kapsaminda: true })))
})

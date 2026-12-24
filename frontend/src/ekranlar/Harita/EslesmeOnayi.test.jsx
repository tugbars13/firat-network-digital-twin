import { fireEvent, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import EslesmeOnayi from './EslesmeOnayi.jsx'

const VET = { kod: 'VET', ad: 'Veteriner Fakültesi', durum: 'bekliyor', geri_alinabilir: false }
const ADAY = { kod: 'B177', ad: 'Adsız yapı', neden: 'konum', mesafe_m: 2, alan_m2: 2849 }
const DURUM = { karar_verilen: 8, toplam: 20, binalar: [VET] }

function ciz(props = {}) {
  const f = { onKarar: vi.fn(), onHayir: vi.fn(), onKapat: vi.fn() }
  render(<EslesmeOnayi durum={DURUM} soru={VET} aday={ADAY} sonKarar={null} {...f} {...props} />)
  return f
}

it('soru, ilerleme; Enter = Evet, Backspace = Hayır; elle ad alanı yok', () => {
  const f = ciz()
  expect(screen.getByRole('heading')).toHaveTextContent('VET – Veteriner Fakültesi = bu bina mı?')
  expect(screen.getByTestId('eslesme-ilerleme')).toHaveTextContent('8 / 20')
  expect(screen.queryByRole('textbox')).not.toBeInTheDocument()
  expect(screen.getByRole('region')).toHaveFocus()
  fireEvent.keyDown(document.activeElement, { key: 'Enter' })
  expect(f.onKarar).toHaveBeenCalledWith('VET', 'evet', 'B177')
  fireEvent.keyDown(document.activeElement, { key: 'Backspace' })
  expect(f.onHayir).toHaveBeenCalledOnce()
})

it('öneri yoksa: haritada tıkla; Evet/Hayır yok, diğer iki düğme var', () => {
  const f = ciz({ aday: null })
  expect(screen.getByText('Haritada doğru binaya tıkla.')).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /Evet/ })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Haritada yok' }))
  fireEvent.click(screen.getByRole('button', { name: 'Emin değilim' }))
  expect(f.onKarar.mock.calls).toEqual([['VET', 'haritada_yok'], ['VET', 'emin_degil']])
})

it('bitince sonuç listesi ve yeniden sorma', () => {
  const f = ciz({ soru: null, aday: null, durum: { ...DURUM, binalar: [{ ...VET, durum: 'emin_degil', geri_alinabilir: true }] } })
  expect(screen.getByText('emin değilim')).toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'VET yeniden sor' }))
  expect(f.onKarar).toHaveBeenCalledWith('VET', 'geri_al')
})

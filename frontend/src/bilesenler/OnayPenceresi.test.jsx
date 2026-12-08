import { fireEvent, render, screen } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import OnayPenceresi from './OnayPenceresi.jsx'

it('listeyi gösterir; Vazgeç odakta; Esc ve Vazgeç iptal, "Hepsini sil" onay', () => {
  const evet = vi.fn(); const hayir = vi.fn()
  const kodlar = Array.from({ length: 30 }, (_, i) => `L${String(i).padStart(4, '0')}`)
  render(<OnayPenceresi baslik="Birlikte silinecekler var" mesaj="MUH-AS01'in bağlantıları var" ozet="30 bağlantı"
    gruplar={[{ alan: 'baglantilar', ad: 'bağlantı', kodlar }]} onEvet={evet} onHayir={hayir} />)
  expect(screen.getByRole('alertdialog')).toHaveTextContent('30 bağlantı')
  expect(screen.getByText('ve 6 tane daha')).toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Vazgeç' })).toHaveFocus()
  fireEvent.keyDown(window, { key: 'Escape' })
  fireEvent.click(screen.getByRole('button', { name: 'Hepsini sil' }))
  expect(hayir).toHaveBeenCalledTimes(1)
  expect(evet).toHaveBeenCalledTimes(1)
})

it('boş bina silme: kısa mesaj, liste yok, düğme "Sil"; odak Vazgeç\'te', () => {
  const evet = vi.fn()
  render(<OnayPenceresi baslik="Bina silinsin mi?" mesaj="SPR binası silinecek. Bu işlem geri alınamaz." evetMetni="Sil"
    onEvet={evet} onHayir={() => {}} />)
  expect(screen.getByRole('alertdialog')).toHaveTextContent('SPR binası silinecek. Bu işlem geri alınamaz.')
  expect(screen.queryByText(/Birlikte silinecek/)).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Vazgeç' })).toHaveFocus()
  expect(screen.queryByRole('button', { name: 'Hepsini sil' })).not.toBeInTheDocument()
  fireEvent.click(screen.getByRole('button', { name: 'Sil' }))
  expect(evet).toHaveBeenCalledTimes(1)
})

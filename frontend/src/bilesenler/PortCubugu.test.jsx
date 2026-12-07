import { render, screen } from '@testing-library/react'
import { expect, it } from 'vitest'
import PortCubugu, { doluluk } from './PortCubugu.jsx'

it('doluluk eşikleri: %75 sarı, %90 kırmızı; kapasite yoksa null', () => {
  expect(doluluk(10, 24).seviye).toBe('iyi')
  expect(doluluk(18, 24).seviye).toBe('uyari')
  expect(doluluk(22, 24).seviye).toBe('hata')
  expect(doluluk(30, 24).oran).toBe(1)
  expect(doluluk(10, null)).toBeNull()
})

it('çubuk ve metin; kapasitesiz cihazda açıklama', () => {
  const { unmount } = render(<PortCubugu port={{ kullanilan: 10, kapasite: 24, bos: 14 }} />)
  expect(screen.getByRole('meter', { name: 'Port doluluğu: 10 / 24' })).toBeInTheDocument()
  unmount()
  render(<PortCubugu port={{ kullanilan: 10, kapasite: null, bos: null }} />)
  expect(screen.getByText(/kapasite bilinmiyor/)).toBeInTheDocument()
})

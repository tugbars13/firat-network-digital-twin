// Bildirimler (P6b): süreler (başarı 4 sn, uyarı listesi 8 sn) ve ✕ düğmesi. Sahte saat: beklemeden sınanır.
// Klavyeyle kapatma (Tab → Enter) gerçek tarayıcıda sınanır: e2e/genislik.spec.js.
import { act, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { BildirimSaglayici, useBildirim } from '../durum/Bildirimler.jsx'
import BildirimListesi from './BildirimListesi.jsx'

let bildir
function Yakala() { bildir = useBildirim().bildir; return null }
const kur = () => render(<BildirimSaglayici><Yakala /><BildirimListesi /></BildirimSaglayici>)
const sayi = () => screen.queryAllByTestId('bildirim').length

beforeEach(() => vi.useFakeTimers())
afterEach(() => vi.useRealTimers())

describe('bildirim listesi', () => {
  it('başarı 4 sn sonra kapanır', () => {
    kur()
    act(() => bildir({ seviye: 'basari', baslik: 'Kaydedildi', mesaj: '' }))
    act(() => vi.advanceTimersByTime(3900))
    expect(sayi()).toBe(1)
    act(() => vi.advanceTimersByTime(200))
    expect(sayi()).toBe(0)
  })

  it('uyarı listesi içeren bildirim 8 sn kalır', () => {
    kur()
    act(() => bildir({ seviye: 'uyari', baslik: 'Kaydedildi, 1 yeni uyarı', mesaj: '', ayrintilar: ['Z1 hiçbir cihaza bağlı değil'] }))
    act(() => vi.advanceTimersByTime(7900))
    expect(sayi()).toBe(1)
    act(() => vi.advanceTimersByTime(200))
    expect(sayi()).toBe(0)
  })

  it('her bildirimde ✕: gerçek bir düğme (klavyeyle odaklanır), başlıkla adlandırılmış; basınca kapanır', () => {
    kur()
    act(() => bildir({ seviye: 'hata', baslik: 'Çakışma', mesaj: ' boş port yok' }))
    const kapat = screen.getByRole('button', { name: 'Bildirimi kapat: Çakışma' })
    expect(kapat).toHaveAttribute('type', 'button')
    kapat.focus()
    expect(kapat).toHaveFocus()
    fireEvent.click(kapat)
    expect(sayi()).toBe(0)
  })
})

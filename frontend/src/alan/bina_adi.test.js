import { expect, it } from 'vitest'
import { adsizMi, binaEtiketi } from './bina_adi.js'

it('adsız yapının etiketi yok', () => {
  expect(adsizMi({ ad: 'Adsız yapı' })).toBe(true)
  expect(binaEtiketi({ kod: 'B012', ad: 'Adsız yapı' })).toBeNull()
})

it('etiket her zaman ad, hiçbir zaman kod', () => {
  expect(binaEtiketi({ kod: 'MUH', ad: 'Mühendislik Fakültesi Dekanlığı' })).toBe('Mühendislik Fakültesi')
  expect(binaEtiketi({ kod: 'B151', ad: 'Kütüphane' })).toBe('Kütüphane')
})

it('baştaki üniversite öneki atılır; ad yalnız önekse ya da üniversite sözcüğü başka yerdeyse kalır', () => {
  const e = (ad) => binaEtiketi({ kod: 'B001', ad })
  expect(e('Fırat Üniversitesi Kültür Park')).toBe('Kültür Park')
  expect(e('Elazığ Fırat Üniversitesi Tıp Fakültesi')).toBe('Tıp Fakültesi')
  expect(e('Elazıg Fırat Universitesi Tıp Fakultesi')).toBe('Tıp Fakultesi')
  expect(e('FIRAT ÜNİVERSİTESİ Rektörlük')).toBe('Rektörlük')
  expect(e('Fırat Üniversitesi')).toBe('Fırat Üniversitesi')
  expect(e('Üniversite Mahallesi Lojmanları')).toBe('Üniversite Mahallesi Lojmanları')
  expect(e('Üniversite Evi')).toBe('Üniversite Evi')
})

it('bilgi taşımayan ekler düşer; anlamlı son sözcük kalır', () => {
  const e = (ad) => binaEtiketi({ kod: 'B001', ad })
  expect(e('Bilgisayar Mühendisliği Bölümü')).toBe('Bilgisayar Mühendisliği')
  expect(e('Bilgi İşlem Daire Başkanlığı (veri merkezi)')).toBe('Bilgi İşlem Daire Başkanlığı')
  expect(e('Fırat üniversite hastanesi Acil servisi')).toBe('Acil servisi')
  expect(e('Enformatik Birimi')).toBe('Enformatik Birimi')
  expect(e('Fen Bilimleri Enstitüsü')).toBe('Fen Bilimleri Enstitüsü')
})

it('uzun ad, önek atıldıktan sonra kısaltılır', () => {
  expect(e34('İktisadi ve İdari Bilimler Fakültesi')).toBe('İktisadi ve İdari Bilimler Fakültesi')
  expect(e34('Hayvan Hastanesi Dölleme ve Suni Tohumlama Kliniği')).toBe('Hayvan Hastanesi Dölleme ve Suni To…')
  expect(e34('Fırat Üniversitesi İlahiyat Fakültesi')).toBe('İlahiyat Fakültesi')
})
const e34 = (ad) => binaEtiketi({ kod: 'IIBF', ad })

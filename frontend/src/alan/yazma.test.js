import { describe, expect, it } from 'vitest'
import { adayGorunumu, birakilanBina, degisenAlanlar, elenmeMetni, kaynakDoluMetni, ozetFarki, paletGruplari, yazmaBildirimi } from './yazma.js'

const OZET = { once: { spof: 25, yedeksiz_bina: 11, asiri_abonelik_20_1: 9, cevrimdisi_bina: 0 },
  sonra: { spof: 26, yedeksiz_bina: 12, asiri_abonelik_20_1: 9, cevrimdisi_bina: 0 } }

describe('yazma bildirimi', () => {
  it('değişen sayaçlar; değişmeyen yazılmaz', () => {
    expect(ozetFarki(OZET)).toEqual(['SPOF 25 → 26', 'Yedeksiz bina 11 → 12'])
    expect(ozetFarki(null)).toEqual([])
  })
  it('yeni uyarı varsa sarı ve listeli, yoksa yeşil', () => {
    const b = yazmaBildirimi('Kablo silindi', { uyarilar: [{ mesaj: 'MUH artık yedeksiz' }], ozet: OZET })
    expect(b).toMatchObject({ seviye: 'uyari', baslik: 'Kablo silindi' })
    expect(b.ayrintilar).toEqual(['MUH artık yedeksiz', 'SPOF 25 → 26', 'Yedeksiz bina 11 → 12'])
    expect(yazmaBildirimi('Cihaz eklendi', { uyarilar: [] }).seviye).toBe('basari')
  })
})

describe('sürükle-bırak ve kablo çekme', () => {
  const nodes = [
    { id: 'grup:A', type: 'grup', position: { x: 0, y: 0 }, width: 100, height: 50, data: { bina: 'A' } },
    { id: 'A-AS01', type: 'cihaz', parentId: 'grup:A', position: { x: 10, y: 10 }, width: 20, height: 20, data: {} },
    { id: 'C1', type: 'cihaz', position: { x: 200, y: 0 }, width: 20, height: 20, data: {} },
  ]
  it('bırakılan nokta hangi binanın grubunda', () => {
    expect(birakilanBina({ x: 50, y: 25 }, nodes)).toBe('A')
    expect(birakilanBina({ x: 210, y: 5 }, nodes)).toBeNull()       // grup dışında (çekirdek satırı)
  })
  it('aday taşıyan düğümler açık kalır; görünür aday cihazlar ayrıca işaretlenir', () => {
    const temsil = { 'A-AS01': 'A-AS01', 'A-AP1': 'ap:A-AS01', 'B-AS01': 'grup:B', C1: 'C1' }
    const g = adayGorunumu(new Set(['A-AP1', 'B-AS01']), temsil, 'C1')
    expect([...g.acik].sort()).toEqual(['C1', 'ap:A-AS01', 'grup:B'])
    expect([...g.dogrudan]).toEqual([])
    expect([...adayGorunumu(new Set(['A-AS01']), temsil, 'C1').dogrudan]).toEqual(['A-AS01'])
  })
})

it('palet: erişim önce, çekirdek sonda; bilinmeyen tür en sonda', () => {
  const k = [{ model: 'c', tur: 'CORE' }, { model: 'x', tur: 'ROUTER' }, { model: 'a', tur: 'ACCESS' }, { model: 'p', tur: 'AP' }]
  expect(paletGruplari(k).map((g) => g.tur)).toEqual(['ACCESS', 'AP', 'CORE', 'ROUTER'])
})

it('düzenleme: yalnız değişen alanlar; IP boşaltılırsa null (IP kaldırılır)', () => {
  const eski = { ad: 'A', kat: 1, yonetim_ip: '10.1.3.1', model: 'M' }
  expect(degisenAlanlar(eski, { ...eski })).toEqual({})
  expect(degisenAlanlar(eski, { ...eski, kat: '3', yonetim_ip: '' })).toEqual({ kat: 3, yonetim_ip: null })
  expect(degisenAlanlar(eski, { ...eski, ad: 'B', model: 'N' })).toEqual({ ad: 'B', model: 'N' })
})

describe('kablo neden çekilemiyor (metin adaylar ucunun yanıtından)', () => {
  it('kaynak doluysa sayılarla: "Boş port yok (1/1 dolu)"', () => {
    const a = { kaynak: 'MUH-AP001', kaynak_dolu: true, kaynak_port: { kullanilan: 1, kapasite: 1, bos: 0 }, adaylar: [], elenen: {} }
    expect(kaynakDoluMetni(a)).toBe('Boş port yok (1/1 dolu)')
  })
  it('ekran kendisi hesaplamaz: kaynak_dolu false ise sayılar dolu görünse de metin yok', () => {
    expect(kaynakDoluMetni({ kaynak_dolu: false, kaynak_port: { kullanilan: 1, kapasite: 1 } })).toBeNull()
    expect(kaynakDoluMetni(null)).toBeNull()
  })
  it('model bilinmiyorsa (kapasite yok) sayısız', () => {
    expect(kaynakDoluMetni({ kaynak_dolu: true, kaynak_port: null })).toBe('Boş port yok')
  })
  it('soluk hedefin nedeni elenen listesinden', () => {
    const a = { elenen: { 'port-dolu': ['MUH-AP002'], 'ayni-kablo': ['MUH-AS01'], 'tanimsiz-tur': [], 'ust-hat-siniri': [] } }
    expect(elenmeMetni(a, 'MUH-AP002')).toBe('MUH-AP002: boş port yok')
    expect(elenmeMetni(a, 'MUH-AS01')).toBe('MUH-AS01: bu iki cihaz arasında aynı türde kablo zaten var')
    expect(elenmeMetni(a, 'MUH-AS05')).toBeNull()
  })
})

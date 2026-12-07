import { expect, it } from 'vitest'
import { SEKMELER, VARSAYILAN_SEKME, acilisKampusu } from './sekmeler.js'

const L = [{ kod: 'deneme' }, { kod: 'firat' }]

it('açılış kampüsü: hatırlanan varsa o, yoksa (ya da silinmişse) ilk; liste boşsa null', () => {
  expect(acilisKampusu(L, 'firat')).toBe('firat')
  expect(acilisKampusu(L, null)).toBe('deneme')
  expect(acilisKampusu(L, 'silinmis')).toBe('deneme')
  expect(acilisKampusu([], 'firat')).toBeNull()
})

it('7 sekme; varsayılan sekme listede ve hazır', () => {
  expect(SEKMELER).toHaveLength(7)
  expect(SEKMELER.find((s) => s.yol === VARSAYILAN_SEKME)?.hazir).toBe(true)
})

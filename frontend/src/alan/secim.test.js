import { expect, it } from 'vitest'
import { seciliBinasi } from './secim.js'

const B = [{ kod: 'MUH' }]
const C = [{ kod: 'MUH-AS01', bina: 'MUH' }, { kod: 'MUH-DS01', bina: 'MUH' }]
const L = [{ kod: 'L1', kaynak: 'MUH-AS01', hedef: 'MUH-DS01' }]

it('bina, cihaz ve bağlantı kodundan binaya; bilinmeyen ya da boş → null', () => {
  expect(seciliBinasi('MUH', B, C, L)).toBe('MUH')
  expect(seciliBinasi('MUH-AS01', B, C, L)).toBe('MUH')
  expect(seciliBinasi('L1', B, C, L)).toBe('MUH')
  expect(seciliBinasi('L1', B, C)).toBeNull()             // bağlantı listesi yoksa
  expect(seciliBinasi('YOK', B, C, L)).toBeNull()
  expect(seciliBinasi(null, B, C, L)).toBeNull()
})

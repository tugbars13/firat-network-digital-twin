// Ağ kapsamı (ADR-035): bina ağ tasarımına dahil mi? Backend'in kuralıyla aynı (backend/app/alan/ag_kapsami.py):
// alan yoksa (Fırat CSV'si, eski yanıt) bina kapsamdadır. Kapsam dışı bina 2B/3B'de gri çizilir, Mantıksal'da görünmez.

/** Örnek: kapsamdaMi({kod: 'MUH'}) → true; kapsamdaMi({kod: 'B012', ag_kapsaminda: false}) → false */
export function kapsamdaMi(bina) {
  return bina?.ag_kapsaminda !== false
}

"""Otomatik verilmiş "Bina N" adları "Adsız yapı" olur (ADR-038, 24 Aralık 2026). Yalnız veri; şema değişmez.

Neden göç, neden yeniden içe aktarma değil? --yeniden kampüsü siler: elle verilen adlar (Kütüphane, Yemekhane …) ve 3B
zemini giderdi. Burada yalnız ad_kaynagi "varsayılan" olan ve adı tam "Bina <sayı>" biçimindeki satırlar değişir; elle
girilen ya da açık veriden gelen ada dokunulmaz.
Geri alma: numara koddan gelir (B012 → "Bina 12"; içe aktarma ikisini aynı sayıdan üretiyordu).

Revision ID: 0007
Revises: 0006
"""
from typing import Sequence, Union

from alembic import op

revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Şeklin içindeki ad da aynı olsun (properties.ad). Şekilsiz binada sekil JSON 'null' olabilir.
_SEKIL = ("UPDATE bina SET sekil = jsonb_set(sekil, '{properties,ad}', to_jsonb(ad)) "
          "WHERE ad_kaynagi = 'varsayılan' AND jsonb_typeof(sekil->'properties') = 'object'")


def upgrade() -> None:
    op.execute("UPDATE bina SET ad = 'Adsız yapı' WHERE ad_kaynagi = 'varsayılan' AND ad ~ '^Bina [0-9]+$'")
    op.execute(_SEKIL)


def downgrade() -> None:
    op.execute("UPDATE bina SET ad = 'Bina ' || (substring(kod from '[0-9]+$')::int) "
               "WHERE ad_kaynagi = 'varsayılan' AND ad = 'Adsız yapı' AND kod ~ '[0-9]+$'")
    op.execute(_SEKIL)

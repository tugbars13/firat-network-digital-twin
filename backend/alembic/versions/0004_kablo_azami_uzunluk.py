"""kablo_turu.azami_uzunluk_m: kablo türünün azami uzunluğu (H2-K7, ADR-022; 2 Aralık 2026).

Neden tabloda (kodda sabit değil)? Sınır kablo türünün özelliğidir; yeni bir kablo türü eklenince ya da
bir kaynak bulununca yalnız VERİ değişir, kural kodu değişmez. Boş (NULL) = sınır bilinmiyor, denetlenmez.

Genel tohum kayıtlarının değerleri TASARIM VARSAYIMIDIR (kaynak uydurulmadı; docs/kaynaklar.md bölüm 5'te
bekleyenler arasında): Cat6 100 m, OM4 10G 400 m, OM4 40G 150 m, OS2 (10G ve 40G) 10.000 m.

Revision ID: 0004
Revises: 0003
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0004'
down_revision: Union[str, Sequence[str], None] = '0003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Genel tohum kayıtları (kampus_id boş) için tasarım varsayımı değerleri; aktarim_eslemesi.KABLO_TURLERI ile aynı.
AZAMI = {
    "Bakır Cat6 1G": 100,
    "Çok modlu fiber OM4 10G (bina içi)": 400,
    "Çok modlu fiber OM4 40G (bina içi)": 150,
    "Tek modlu fiber OS2 10G (binalar arası)": 10000,
    "Tek modlu fiber OS2 40G (binalar arası)": 10000,
}


def upgrade() -> None:
    """Sütunu ekler; var olan GENEL tohum kayıtlarına değerleri yazar (kampüse özel kayıtlara dokunmaz)."""
    op.add_column('kablo_turu', sa.Column('azami_uzunluk_m', sa.Integer(), nullable=True))
    tablo = sa.table('kablo_turu', sa.column('ad', sa.String), sa.column('kampus_id', sa.Integer),
                     sa.column('azami_uzunluk_m', sa.Integer))
    for ad, metre in AZAMI.items():
        op.execute(tablo.update().where(tablo.c.ad == ad, tablo.c.kampus_id.is_(None))
                   .values(azami_uzunluk_m=metre))


def downgrade() -> None:
    """Sütunu kaldırır (değerler kaybolur; tohumdan yeniden üretilebilir)."""
    op.drop_column('kablo_turu', 'azami_uzunluk_m')

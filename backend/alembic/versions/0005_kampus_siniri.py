"""kampus.sinir ve kampus.sinir_kaynagi: kampüs sınırı (ADR-034, 13 Aralık 2026).

Neden? OSM'den içe aktarılan kampüsün sınırı (Fırat: OSM way 438269427) saklanır ve Harita'da yeşil çizgiyle
gösterilir. sinir: GeoJSON geometrisi (Polygon ya da MultiPolygon, koordinatlar [boylam, enlem]); boş (NULL) =
sınır bilinmiyor (bugünkü bütün kampüsler, firat dahil). sinir_kaynagi: atıf ve veri tarihi
("OpenStreetMap way/438269427, veri tarihi …; © OpenStreetMap katkıcıları (ODbL)").

Neden kampus.ek (JSONB) yerine sütun? "ek" yalnız CSV'den gelip tabloda karşılığı olmayan sütunlar içindir
(sql_modelleri.py); yeni bir alana gerçekten ihtiyaç olunca göçle sütun eklenir.

Var olan satırlara dokunmaz (iki sütun da boş başlar). Geri alma iki sütunu kaldırır (sınırlar kaybolur;
OSM'den yeniden içe aktarılarak üretilebilir).

Revision ID: 0005
Revises: 0004
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401  (0001 ile aynı metin türü: AutoString)
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0005'
down_revision: Union[str, Sequence[str], None] = '0004'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('kampus', sa.Column('sinir', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('kampus', sa.Column('sinir_kaynagi', sqlmodel.sql.sqltypes.AutoString(), nullable=True))


def downgrade() -> None:
    op.drop_column('kampus', 'sinir_kaynagi')
    op.drop_column('kampus', 'sinir')

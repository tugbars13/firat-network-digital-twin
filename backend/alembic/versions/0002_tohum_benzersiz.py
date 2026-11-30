"""Tohum benzersizliği: cihaz_katalogu (kampus_id, model) ve kablo_turu (kampus_id, ad)
UNIQUE NULLS NOT DISTINCT. Neden? Aktarım tekrar çalışınca sentetik katalog iki kez
eklenmesin; kampus_id boş (genel) kayıtlarda da NULL'lar eşit sayılsın (PostgreSQL 15+).

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-30 12:47:16.560162

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  (otomatik üretilen göçler sqlmodel.sql.sqltypes.AutoString kullanır)


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """İki benzersizlik kuralını ekler."""
    op.create_unique_constraint('uq_cihaz_katalogu_model', 'cihaz_katalogu', ['kampus_id', 'model'], postgresql_nulls_not_distinct=True)
    op.create_unique_constraint('uq_kablo_turu_ad', 'kablo_turu', ['kampus_id', 'ad'], postgresql_nulls_not_distinct=True)


def downgrade() -> None:
    """İki kuralı kaldırır (veri silinmez)."""
    op.drop_constraint('uq_kablo_turu_ad', 'kablo_turu', type_='unique')
    op.drop_constraint('uq_cihaz_katalogu_model', 'cihaz_katalogu', type_='unique')

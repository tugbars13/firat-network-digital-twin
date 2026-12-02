"""cihaz.yonetim_ip boş bırakılabilir (H2-K12, 2 Aralık 2026).

Neden? Kullanıcı bir cihazı yönetim IP'si OLMADAN ekleyebilmeli (ör. adres planı henüz belli değil,
yönetilmeyen basit bir AP). IP önerisi varsayılandır; gövdede "yonetim_ip": null açıkça "IP'siz" demektir.
Benzersizlik kuralı (uq_cihaz_kampus_ip) aynı kalır: PostgreSQL'de NULL'lar birbirine eşit sayılmaz,
yani birden çok IP'siz cihaz olabilir, ama aynı IP iki cihazda olamaz.

Revision ID: 0003
Revises: 0002
"""
from typing import Sequence, Union

from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0003'
down_revision: Union[str, Sequence[str], None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """NOT NULL kısıtını kaldırır (veri değişmez)."""
    op.alter_column('cihaz', 'yonetim_ip', existing_type=postgresql.INET(), nullable=True)


def downgrade() -> None:
    """NOT NULL'ı geri koyar. IP'siz cihaz varsa PostgreSQL reddeder ve geri alma durur: veri sessizce
    silinmesin ya da uydurma IP yazılmasın diye bilerek böyle; önce o cihazlara IP verilmelidir."""
    op.alter_column('cihaz', 'yonetim_ip', existing_type=postgresql.INET(), nullable=False)

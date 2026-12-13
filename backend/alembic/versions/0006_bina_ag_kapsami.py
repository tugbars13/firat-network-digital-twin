"""bina.ag_kapsaminda ve bina.ad_kaynagi (ADR-035, 13 Aralık 2026).

Neden? Kampüs Overture'dan kurulunca sınır içindeki bütün binalar (Fırat: 327) sisteme girer; ağ yalnız bazılarına
kurulur. ag_kapsaminda: bina ağ tasarımına dahil mi (kapsam dışı bina analiz uyarılarına girmez, ona cihaz eklenemez;
alan/ag_kapsami.py). ad_kaynagi: binanın adı nereden geldi ("OpenStreetMap", "Meta (Overture yerleri)", "varsayılan" =
"Bina N", "elle" = ağ yöneticisi değiştirdi); panelde şekil kaynağıyla birlikte gösterilir.

Neden ad_kaynagi için bina.ek (JSONB) yerine sütun? "ek" yalnız CSV'den gelip tabloda karşılığı olmayan sütunlar içindir
(0005'teki ilke); ad kaynağı konum_kaynagi ve sekil_kaynagi gibi kalıcı, gösterilen bir alandır.

Var olan satırlar: ag_kapsaminda = true (bugünkü bütün kampüslerde ağ kuruluydu ya da kural her binaya uygulanıyordu;
davranış değişmez), ad_kaynagi boş. firat-osm sonra --yeniden ile Overture'dan kurulunca binaları false yazılır.
Geri alma iki sütunu kaldırır.

Revision ID: 0006
Revises: 0005
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401  (0001 ile aynı metin türü: AutoString)
from alembic import op

revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('bina', sa.Column('ag_kapsaminda', sa.Boolean(), server_default=sa.text('true'), nullable=False))
    op.add_column('bina', sa.Column('ad_kaynagi', sqlmodel.sql.sqltypes.AutoString(), nullable=True))


def downgrade() -> None:
    op.drop_column('bina', 'ad_kaynagi')
    op.drop_column('bina', 'ag_kapsaminda')

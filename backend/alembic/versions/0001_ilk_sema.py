"""İlk şema: sekiz tablo (kampus, bina, cihaz_katalogu, kablo_turu, cihaz, baglanti,
taslak, taslak_degisiklik). Plan bölüm 3.2 + 30 Kasım kararları (bina.veri_merkezi_mi ve
kısmi benzersiz indeks; bina→cihaz ve cihaz→bağlantı FK'leri NO ACTION).

"alembic revision --autogenerate" ile üretildi ve elle gözden geçirildi: CHECK kısıtları,
now() varsayılanları ve kısmi indeks (uq_bina_tek_veri_merkezi) yerinde. downgrade tabloları
ters sırada (önce bağlantı, en son kampüs) siler; yabancı anahtarlar buna göre.

Revision ID: 0001
Revises: 
Create Date: 2026-11-30 12:14:35.352855

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
import sqlmodel  # noqa: F401  (otomatik üretilen göçler sqlmodel.sql.sqltypes.AutoString kullanır)
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '0001'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Tabloları kurar (alembic upgrade head)."""
    op.create_table('kampus',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kod', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('ad', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('aciklama', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('sentetik', sa.Boolean(), server_default=sa.text('true'), nullable=False),
    sa.Column('ayarlar', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
    sa.Column('surum', sa.Integer(), server_default=sa.text('1'), nullable=False),
    sa.Column('olusturma', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('guncelleme', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('ek', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kod')
    )
    op.create_table('bina',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=False),
    sa.Column('kod', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('ad', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('tur', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('kat', sa.Integer(), nullable=False),
    sa.Column('kullanici', sa.Integer(), nullable=False),
    sa.Column('kritik', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('veri_merkezi_mi', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('enlem', sa.Float(), nullable=False),
    sa.Column('boylam', sa.Float(), nullable=False),
    sa.Column('bolge', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('yerleske', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('konum_kaynagi', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('deger_turu', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('elle_degerler', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('sekil', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.Column('sekil_kaynagi', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('ek', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.CheckConstraint('kat >= 1', name='ck_bina_kat'),
    sa.CheckConstraint('kullanici >= 0', name='ck_bina_kullanici'),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kampus_id', 'kod', name='uq_bina_kampus_kod')
    )
    op.create_index(op.f('ix_bina_kampus_id'), 'bina', ['kampus_id'], unique=False)
    op.create_index('uq_bina_tek_veri_merkezi', 'bina', ['kampus_id'], unique=True, postgresql_where=sa.text('veri_merkezi_mi'))
    op.create_table('cihaz_katalogu',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=True),
    sa.Column('model', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('tur', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('port_sayisi', sa.Integer(), nullable=False),
    sa.Column('port_hizi_gbps', sa.Numeric(), nullable=False),
    sa.Column('uplink_sayisi', sa.Integer(), server_default=sa.text('0'), nullable=False),
    sa.Column('uplink_hizi_gbps', sa.Numeric(), nullable=True),
    sa.Column('birim_fiyat', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('para_birimi', sqlmodel.sql.sqltypes.AutoString(), server_default='TRY', nullable=False),
    sa.Column('fiyat_kaynagi', sqlmodel.sql.sqltypes.AutoString(), server_default='Kasım 2026 tasarım varsayımı', nullable=False),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('kablo_turu',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=True),
    sa.Column('ad', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('ortam', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('hiz_gbps', sa.Numeric(), nullable=False),
    sa.Column('metre_fiyati', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('sabit_maliyet', sa.Numeric(precision=12, scale=2), nullable=True),
    sa.Column('para_birimi', sqlmodel.sql.sqltypes.AutoString(), server_default='TRY', nullable=False),
    sa.Column('fiyat_kaynagi', sqlmodel.sql.sqltypes.AutoString(), server_default='Kasım 2026 tasarım varsayımı', nullable=False),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_table('taslak',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=False),
    sa.Column('ad', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('aciklama', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('durum', sqlmodel.sql.sqltypes.AutoString(), server_default='acik', nullable=False),
    sa.Column('salt_okunur', sa.Boolean(), server_default=sa.text('false'), nullable=False),
    sa.Column('temel_surum', sa.Integer(), nullable=False),
    sa.Column('olusturma', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('kapanis', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("durum IN ('acik', 'onaylandi', 'vazgecildi')", name='ck_taslak_durum'),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_taslak_kampus_id'), 'taslak', ['kampus_id'], unique=False)
    op.create_table('cihaz',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=False),
    sa.Column('kod', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('ad', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('tur', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('rol', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('bina_id', sa.Integer(), nullable=False),
    sa.Column('katalog_id', sa.Integer(), nullable=True),
    sa.Column('kat', sa.Integer(), nullable=True),
    sa.Column('yonetim_ip', postgresql.INET(), nullable=False),
    sa.Column('durum', sqlmodel.sql.sqltypes.AutoString(), server_default='up', nullable=False),
    sa.Column('ek', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.ForeignKeyConstraint(['bina_id'], ['bina.id'], ),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['katalog_id'], ['cihaz_katalogu.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kampus_id', 'kod', name='uq_cihaz_kampus_kod'),
    sa.UniqueConstraint('kampus_id', 'yonetim_ip', name='uq_cihaz_kampus_ip')
    )
    op.create_index(op.f('ix_cihaz_bina_id'), 'cihaz', ['bina_id'], unique=False)
    op.create_index(op.f('ix_cihaz_kampus_id'), 'cihaz', ['kampus_id'], unique=False)
    op.create_table('taslak_degisiklik',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('taslak_id', sa.Integer(), nullable=False),
    sa.Column('sira', sa.Integer(), nullable=False),
    sa.Column('islem', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('varlik', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('kod', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('veri', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.CheckConstraint("islem IN ('ekle', 'guncelle', 'sil')", name='ck_taslak_degisiklik_islem'),
    sa.CheckConstraint("varlik IN ('bina', 'cihaz', 'baglanti')", name='ck_taslak_degisiklik_varlik'),
    sa.ForeignKeyConstraint(['taslak_id'], ['taslak.id'], ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('taslak_id', 'sira', name='uq_taslak_degisiklik_sira')
    )
    op.create_index(op.f('ix_taslak_degisiklik_taslak_id'), 'taslak_degisiklik', ['taslak_id'], unique=False)
    op.create_table('baglanti',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('kampus_id', sa.Integer(), nullable=False),
    sa.Column('kod', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('kaynak_cihaz_id', sa.Integer(), nullable=False),
    sa.Column('hedef_cihaz_id', sa.Integer(), nullable=False),
    sa.Column('tur', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('kablo_turu_id', sa.Integer(), nullable=True),
    sa.Column('hiz_gbps', sa.Numeric(), nullable=False),
    sa.Column('uzunluk_m', sa.Integer(), nullable=True),
    sa.Column('uzunluk_dayanagi', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('birincil_yedek', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('srlg', sqlmodel.sql.sqltypes.AutoString(), nullable=True),
    sa.Column('durum', sqlmodel.sql.sqltypes.AutoString(), server_default='up', nullable=False),
    sa.Column('ek', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    sa.CheckConstraint("birincil_yedek IN ('PRIMARY', 'BACKUP')", name='ck_baglanti_birincil_yedek'),
    sa.CheckConstraint('kaynak_cihaz_id <> hedef_cihaz_id', name='ck_baglanti_kendine_degil'),
    sa.ForeignKeyConstraint(['hedef_cihaz_id'], ['cihaz.id'], ),
    sa.ForeignKeyConstraint(['kablo_turu_id'], ['kablo_turu.id'], ),
    sa.ForeignKeyConstraint(['kampus_id'], ['kampus.id'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['kaynak_cihaz_id'], ['cihaz.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('kampus_id', 'kod', name='uq_baglanti_kampus_kod')
    )
    op.create_index(op.f('ix_baglanti_hedef_cihaz_id'), 'baglanti', ['hedef_cihaz_id'], unique=False)
    op.create_index(op.f('ix_baglanti_kampus_id'), 'baglanti', ['kampus_id'], unique=False)
    op.create_index(op.f('ix_baglanti_kaynak_cihaz_id'), 'baglanti', ['kaynak_cihaz_id'], unique=False)


def downgrade() -> None:
    """Tabloları siler (alembic downgrade base). Veri de silinir!"""
    op.drop_index(op.f('ix_baglanti_kaynak_cihaz_id'), table_name='baglanti')
    op.drop_index(op.f('ix_baglanti_kampus_id'), table_name='baglanti')
    op.drop_index(op.f('ix_baglanti_hedef_cihaz_id'), table_name='baglanti')
    op.drop_table('baglanti')
    op.drop_index(op.f('ix_taslak_degisiklik_taslak_id'), table_name='taslak_degisiklik')
    op.drop_table('taslak_degisiklik')
    op.drop_index(op.f('ix_cihaz_kampus_id'), table_name='cihaz')
    op.drop_index(op.f('ix_cihaz_bina_id'), table_name='cihaz')
    op.drop_table('cihaz')
    op.drop_index(op.f('ix_taslak_kampus_id'), table_name='taslak')
    op.drop_table('taslak')
    op.drop_table('kablo_turu')
    op.drop_table('cihaz_katalogu')
    op.drop_index('uq_bina_tek_veri_merkezi', table_name='bina', postgresql_where=sa.text('veri_merkezi_mi'))
    op.drop_index(op.f('ix_bina_kampus_id'), table_name='bina')
    op.drop_table('bina')
    op.drop_table('kampus')

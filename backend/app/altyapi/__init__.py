"""Altyapı katmanı: yapılandırma (.env) ve veritabanı bağlantısı.

Neden ayrı? Bağlantı adresi, şifre ve motor gibi "dış dünya" ayrıntıları tek yerde
durur; alan/ katmanı bunları hiç bilmez (ADR-003).
"""

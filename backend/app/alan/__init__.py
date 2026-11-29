"""Alan katmanı: ağ modeli, etki analizi ve kampüs ayarları.

Neden ayrı bir katman? Bu paket saf Python'dur; FastAPI'yi ya da veritabanını
bilmez. Böylece aynı hesap hem doğrulayıcı betikte (scripts/topoloji_dogrula.py)
hem API'de kullanılır ve testler veritabanı olmadan çalışır.
"""

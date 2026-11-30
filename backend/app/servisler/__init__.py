"""Servis katmanı: iş akışları (oku → doğrula → yaz → uyarı üret).

Neden ayrı? api/ yalnız istek ve yanıtla uğraşır, alan/ saf hesap yapar; ikisini ve
depoyu bir iş akışında birleştiren yer burasıdır (ADR-003). İlk servis aktarımdır
(30 Kasım); topoloji ve taslak servisleri H2'de eklenir.
"""

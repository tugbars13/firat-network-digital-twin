"""altyapi/overpass_istemcisi.py: yeniden deneme, sunucu değiştirme, hata (ADR-034). Ağa çıkmaz: httpx.MockTransport."""
import httpx
import pytest

from backend.app.altyapi.overpass_istemcisi import OverpassHatasi, overpass_iste

YANIT = {"osm3s": {"timestamp_osm_base": "2026-12-12T20:18:20Z"}, "elements": [{"type": "way", "id": 1}]}


def istemci(yanitlar, gorulen):
    """Sıradaki yanıtı döndüren sahte sunucu; her isteğin adresini ve sorgusunu gorulen'e yazar."""
    sira = iter(yanitlar)

    def isle(istek: httpx.Request) -> httpx.Response:
        gorulen.append((str(istek.url), istek.content.decode()))
        return next(sira)
    return httpx.Client(transport=httpx.MockTransport(isle))


def test_ilk_denemede_yanit():
    gorulen = []
    assert overpass_iste("[out:json];", sunucular=["https://a/api"], istemci=istemci(
        [httpx.Response(200, json=YANIT)], gorulen)) == YANIT
    assert gorulen[0][0] == "https://a/api" and "data=%5Bout%3Ajson%5D%3B" in gorulen[0][1]


def test_dolu_sunucuda_ustel_bekleyip_yeniden_dener():
    gorulen, beklemeler = [], []
    y = overpass_iste("q", sunucular=["https://a/api"], istemci=istemci(
        [httpx.Response(502), httpx.Response(429), httpx.Response(200, json=YANIT)], gorulen),
        bekle=beklemeler.append, ilk_bekleme_sn=5)
    assert y == YANIT and len(gorulen) == 3 and beklemeler == [5, 10]


def test_kalici_hatada_siradaki_sunucuya_gecer():
    gorulen = []
    y = overpass_iste("q", sunucular=["https://a/api", "https://b/api"], istemci=istemci(
        [httpx.Response(400, text="sorgu hatası"), httpx.Response(200, json=YANIT)], gorulen), bekle=lambda s: None)
    assert y == YANIT and [u for u, _ in gorulen] == ["https://a/api", "https://b/api"]


def test_hicbiri_olmazsa_hata_her_sunucuyu_soyler():
    with pytest.raises(OverpassHatasi, match=r"https://a/api: HTTP 504.*https://b/api: yanıt JSON değil"):
        overpass_iste("q", sunucular=["https://a/api", "https://b/api"], deneme=2, bekle=lambda s: None,
                      istemci=istemci([httpx.Response(504), httpx.Response(504), httpx.Response(200, text="<html>"),
                                       httpx.Response(200, text="<html>")], []))


def test_elements_olmayan_yanit_gecersiz():
    with pytest.raises(OverpassHatasi, match="elements"):
        overpass_iste("q", sunucular=["https://a/api"], deneme=1, istemci=istemci(
            [httpx.Response(200, json={"remark": "runtime error: timeout"})], []))

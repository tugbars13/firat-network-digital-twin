"""3B etiketlerinin yazı tipi: @fontsource/inter'in "latin" ve "latin-ext" parçalarını tek dosyada birleştirir.

Neden? Tarayıcı iki parçayı kendisi birleştirir, ama 3B yazısı (troika) tek dosya okur; eksik Türkçe harfleri (ğ, ş, İ)
internetten tamamlıyor ve "Başkanlığı"nın son harfini kutu çiziyordu. Birleşik dosyayla internet de gerekmez.
Harf aralığı/bitişme tabloları (GSUB, GPOS, GDEF) atılır: etikette gerekmez, dosya küçülür. Yazı tipi: Inter, SIL OFL 1.1.

  python3 docs/araclar/yazi_tipi_birlestir.py        (pip: fonttools; önce frontend'de npm install)
"""
from pathlib import Path

from fontTools.merge import Merger, Options

KOK = Path(__file__).resolve().parents[2] / "frontend"
KAYNAK = KOK / "node_modules/@fontsource/inter"
HEDEF = KOK / "src/tasarim/yazi"

if __name__ == "__main__":
    for kalinlik in (500, 600):          # orta: seviye 2–3 etiket; yarı kalın: seviye 1 (ADR-045)
        parcalar = [str(KAYNAK / f"files/inter-{p}-{kalinlik}-normal.woff") for p in ("latin", "latin-ext")]
        font = Merger(options=Options(drop_tables=["GSUB", "GPOS", "GDEF", "STAT"])).merge(parcalar)
        eksik = [h for h in "abcçdefgğhıijklmnoöprsştuüvyzABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZâîû0123456789….,-()&'" if ord(h) not in font.getBestCmap()]
        assert not eksik, f"eksik harf: {eksik}"
        HEDEF.mkdir(exist_ok=True)
        font.flavor = "woff"
        font.save(HEDEF / f"inter-{kalinlik}.woff")
        (HEDEF / "LICENSE-Inter.txt").write_text((KAYNAK / "LICENSE").read_text(encoding="utf-8"), encoding="utf-8")
        print(f"{HEDEF / f'inter-{kalinlik}.woff'}: {len(font.getBestCmap())} harf")

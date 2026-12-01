"""Kampüse göre değişebilen tasarım parametreleri.

Neden bir ayar nesnesi? Bu sayılar önceden betiklerde sabit olarak yazılıydı ve
yalnız Fırat'a uyuyordu. Başka bir kampüs farklı katsayılar isteyebilir. Değerler
tek bir nesnede toplanınca kod her kampüs için aynı kalır, değişen yalnız ayar olur.

Varsayılanlar bugünkü Fırat örnek kampüsünün değerleridir; bu yüzden ayar nesnesine
geçmek hiçbir sonucu değiştirmez (golden master ile kanıtlanır).

Bu değerlerin hiçbiri ölçüm değildir. Kaynağı olanlar (20:1, Cisco 2013) dışındakiler
tasarım varsayımıdır; bkz. docs/kaynaklar.md.

Yalnız bugün kodda kullanılan alanlar vardır (YAGNI). Fırat'a özgü regresyon sayıları
(108 halka bağlantısı, 13.517 m fiber) ayar değildir; doğrulayıcıda kalır.
"""
from pydantic import BaseModel, ConfigDict, Field


class KampusAyarlari(BaseModel):
    """Bir kampüsün kural katsayıları ve kapasite varsayımları (varsayılan: Fırat)."""

    # frozen: analiz sırasında bir ayar yanlışlıkla değiştirilemesin (değiştirmek = yeni nesne)
    # extra="forbid": yazım hatalı alan adı (ör. "ogrenci_pay") sessizce yok sayılmasın
    model_config = ConfigDict(frozen=True, extra="forbid")

    # --- K1–K5: bina başına cihaz ve port hesabı -------------------------------------
    eszamanli_oran: float = Field(0.6, gt=0, le=1, description="K1: tepe kullanıcının eşzamanlı oranı")
    cihaz_carpani: float = Field(1.2, gt=0, description="K1b: eşzamanlı kullanıcı başına kablosuz cihaz")
    ap_basina_cihaz: int = Field(25, gt=0, description="K2: bir AP'nin taşıdığı eşzamanlı cihaz")
    kablolu_oran: float = Field(0.15, ge=0, le=1, description="K3: kablolu uç oranı (kullanıcıya göre)")
    buyume_payi: float = Field(1.2, ge=1, description="K4: port büyüme payı")
    switch_port: int = Field(48, gt=0, description="K5: erişim switch'i port sayısı")

    # --- K7: yedek hat ------------------------------------------------------------------
    yedek_hat_esigi: int = Field(1500, gt=0, description="K7: bu tepe kullanıcı sayısından itibaren yedek bina hattı gerekir")

    # --- K9: fiber güzergâhı -----------------------------------------------------------
    guzergah_katsayisi: float = Field(1.3, ge=1, description="K9: kuş uçuşu mesafe çarpanı")

    # --- Kapasite (K8 ve sentetik trafik) -------------------------------------------
    asiri_abonelik_hedefi: int = Field(20, gt=0, description="Erişim katmanı aşırı abonelik eşiği (20:1, Cisco 2013)")
    uc_port_gbps: int = Field(1, gt=0, description="Uç port hızı")
    kablosuz_cihaz_mbps: int = Field(2, gt=0, description="Eşzamanlı kablosuz cihaz başına ortalama trafik")
    kablolu_uc_mbps: int = Field(5, gt=0, description="Kablolu uç başına ortalama trafik")
    bina_hatti_gbps: int = Field(10, gt=0, description="K8: bina → dağıtım hattı")
    dagitim_cekirdek_gbps: int = Field(40, gt=0, description="K8: dağıtım → çekirdek hattı")
    ogrenci_payi: float = Field(0.85, ge=0, le=1, description="Aktif-aktif bölüşümde kablosuz trafiğin öğrenci payı")

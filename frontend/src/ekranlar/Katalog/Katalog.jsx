// Katalog ekranı (H3 P7b, docs/arayuz_tasarimi.md 4.4): cihaz modelleri (türe göre kartlar) ve kablo türleri.
//
// Veri: GET katalog/cihazlar (genel/özel, kullanım sayısı: backend sayar) ve GET katalog/kablolar. Ekran hesap yapmaz;
// alan/katalog.js yalnız gruplar ve metinleri biçimler. "Yeni model" yazması durum/yazma.js'ten geçer (başarıda
// kampüsün sorguları yenilenir, kart kendiliğinden görünür; hatada bulgular forma). Korunan kampüste, CSV deposunda
// ve simülasyonda düğme kapalı (backend yine son sözü söyler: 403/405).
// Kullanım sayısı yalnız sayıdır; tıklayınca Mantıksal'da vurgulama sonraya bırakıldı (CLAUDE.md "Bekleyen").
import { useCallback, useState } from 'react'
import { useKatalogCihazlar, useKatalogKablolar, useYazilabilir } from '../../api/sorgular.js'
import { uclar } from '../../api/uclar.js'
import { TUR_AD } from '../../alan/etiketler.js'
import { hataGosterimi } from '../../alan/hata_esleme.js'
import { FIYAT_NOTU, hizMetni, katalogGruplari, metreMetni, portOzeti, tlMetni, yeniModelGovdesi } from '../../alan/katalog.js'
import { simulasyonAktif } from '../../alan/simulasyon.js'
import KatalogFormu from '../../bilesenler/KatalogFormu.jsx'
import { useKampus } from '../../durum/kampus.js'
import { useSimulasyon } from '../../durum/Simulasyon.jsx'
import { useYazma } from '../../durum/yazma.js'
import s from './Katalog.module.css'

function ModelKarti({ m }) {
  return (
    <li className={s.kart} data-testid="model-karti" aria-label={m.model}>
      <div className={s.kartUst}>
        <h4 className={s.modelAd}>{m.model}</h4>
        <span className={`${s.rozet} ${m.genel ? '' : s.ozel}`}
          title={m.genel ? 'Bütün kampüslerde (tohum katalog)' : 'Yalnız bu kampüste (ADR-033)'}>
          {m.genel ? 'genel' : 'bu kampüse özel'}
        </span>
      </div>
      <dl className={s.ozellikler}>
        <div><dt>Port</dt><dd className={s.kod}>{portOzeti(m)}</dd></div>
        <div><dt>Birim fiyat</dt><dd>{tlMetni(m.birim_fiyat)} <span className={s.varsayim}>{FIYAT_NOTU}</span></dd></div>
        <div><dt>Kullanım</dt><dd className={s.kod} data-testid="kullanim" title="Bu kampüste bu modeldeki cihaz sayısı">{m.kullanim ?? 0}</dd></div>
      </dl>
    </li>
  )
}

function KabloTablosu({ kablolar }) {
  return (
    <section className={s.bolum} aria-labelledby="kablo-baslik">
      <h3 id="kablo-baslik" className={s.bolumBaslik}>Kablo türleri <span className={s.sayi}>{kablolar.length}</span></h3>
      <div className={s.tabloKutusu}>
        <table className={s.tablo}>
          <thead>
            <tr><th>Kablo türü</th><th>Ortam</th><th>Hız</th><th>Azami uzunluk</th><th>Metre fiyatı</th><th>Sabit maliyet</th></tr>
          </thead>
          <tbody>
            {kablolar.map((k) => (
              <tr key={k.ad}>
                <td>{k.ad}</td><td>{k.ortam}</td><td className={s.kod}>{hizMetni(k.hiz_gbps)}</td>
                <td className={s.kod}>{metreMetni(k.azami_uzunluk_m)}</td>
                <td className={s.kod}>{tlMetni(k.metre_fiyati)}</td><td className={s.kod}>{tlMetni(k.sabit_maliyet)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className={s.dipnot}>Fiyatlar ve azami uzunluklar {FIYAT_NOTU}; ölçüm ya da üretici verisi değil. Bina içi
        bakır kablonun 100 m sınırı uygulamada denetlenemez (ADR-022).</p>
    </section>
  )
}

export default function Katalog() {
  const kampus = useKampus()
  const sim = useSimulasyon()
  const modeller = useKatalogCihazlar(kampus)
  const kablolar = useKatalogKablolar(kampus)
  const yazilabilir = useYazilabilir(kampus) && !simulasyonAktif(sim)
  const yaz = useYazma()
  const [form, setForm] = useState(null)        // null = kapalı; { alanHatalari, alanIpuclari, anahtar }

  const kapat = useCallback(() => setForm(null), [])
  const kaydet = async (f) => {
    setForm((x) => x && { ...x, alanHatalari: {}, alanIpuclari: {} })
    const yanit = await yaz({
      form: 'katalog-model',
      baslik: `Model eklendi: ${f.model.trim()}`,
      istek: () => uclar.katalogModeliEkle(kampus, yeniModelGovdesi(f)),
      alanHatasi: (alanlar, ipuclari) => setForm((x) => x && { ...x, alanHatalari: alanlar, alanIpuclari: ipuclari }),
    })
    if (yanit) setForm(null)
  }

  const hata = modeller.error ?? kablolar.error
  if (hata) {
    const g = hataGosterimi(hata)
    return <div className={s.ekran}><div className={s.hataKutusu} role="alert"><b>{g.baslik}</b><p>{g.mesaj}</p></div></div>
  }
  if (!modeller.data || !kablolar.data) return <div className={s.ekran}><p className={s.bilgi}>Katalog yükleniyor…</p></div>

  const gruplar = katalogGruplari(modeller.data)
  return (
    <div className={s.ekran}>
      <div className={s.icerik}>
        <header className={s.baslik}>
          <div>
            <h2>Katalog</h2>
            <p className={s.altBaslik}>Cihaz modelleri ve kablo türleri · sentetik veri · fiyatlar {FIYAT_NOTU}</p>
          </div>
          <button type="button" className={s.birincil} disabled={!yazilabilir}
            title={yazilabilir ? 'Bu kampüse özel yeni cihaz modeli' : 'Bu kampüste katalog düzenleme kapalı (salt okunur ya da simülasyon açık)'}
            onClick={() => setForm({ alanHatalari: {}, alanIpuclari: {} })}>+ Yeni model</button>
        </header>

        <section className={s.bolum} aria-labelledby="model-baslik">
          <h3 id="model-baslik" className={s.bolumBaslik}>Cihaz modelleri <span className={s.sayi}>{modeller.data.length}</span></h3>
          <p className={s.bilgi}>Kullanım: bu kampüste o modeldeki cihaz sayısı. Bir türün ilk modeli varsayılandır (model
            seçilmeden eklenen cihaz onu alır).</p>
          {gruplar.map((g) => (
            <section key={g.tur} className={s.grup} aria-label={`${TUR_AD[g.tur] ?? g.tur}: ${g.modeller.length} model`}>
              <h4 className={s.grupBaslik}>{TUR_AD[g.tur] ?? g.tur} <code className={s.turKod}>{g.tur}</code></h4>
              <ul className={s.kartlar}>{g.modeller.map((m) => <ModelKarti key={m.model} m={m} />)}</ul>
            </section>
          ))}
        </section>

        <KabloTablosu kablolar={kablolar.data} />
      </div>
      {form && <KatalogFormu alanHatalari={form.alanHatalari} alanIpuclari={form.alanIpuclari} onKaydet={kaydet} onVazgec={kapat} />}
    </div>
  )
}

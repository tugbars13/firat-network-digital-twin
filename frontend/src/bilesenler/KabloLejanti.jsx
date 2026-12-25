// Açıklama kutusunun kablo bölümü: 2B Harita ve 3B aynı bileşeni kullanır; renkler ve metin alan/kablo_renkleri.js'ten.
import { KEMER_NOTU, KILIF_ACIKLAMASI, KILIF_NOTU, KILIF_RENGI, KOPUK_RENGI, NOTR_RENK, NOTR_RENK_GUNDUZ, ORTAK_KANAL_RENGI, PARLAK_RENGI, hatKalinligi }
  from '../alan/kablo_renkleri.js'

const Cizgi = ({ renk, stil = 'solid', hale, kalin = 3 }) => (
  <span className="cizgi" style={{ borderTop: `${kalin}px ${stil} ${renk}`, boxShadow: hale ? `0 0 6px 2px ${hale}` : 'none' }} />
)

export default function KabloLejanti({ gorunum, simAktif = false, gunduz = false }) {
  const notr = gunduz ? NOTR_RENK_GUNDUZ : NOTR_RENK
  const ucB = gorunum === '3B'
  return (
    <div className="lejant-kablo">
      <p>{ucB ? KEMER_NOTU : 'Çizgi = kablonun yol güzergahı; kalınlık = kapasite; bina seçilince renk = kablo türü (TIA-598).'}</p>
      <div><Cizgi renk={notr} kalin={hatKalinligi(40)} />40G</div>
      <div><Cizgi renk={notr} kalin={hatKalinligi(10)} />10G</div>
      <div><Cizgi renk={notr} stil="dashed" />Kesikli: yedek hat</div>
      {KILIF_ACIKLAMASI.filter((k) => !ucB || k.cins === 'tek-modlu')
        .map((k) => <div key={k.cins}><Cizgi renk={KILIF_RENGI[k.cins]} />Seçili bina: {k.ad}</div>)}
      {ucB && <div><Cizgi renk={ORTAK_KANAL_RENGI[gunduz ? 'gunduz' : 'gece']} kalin={7} />Ortak kanal: birincil ve yedek aynı yolda</div>}
      {simAktif && <div><Cizgi renk={KOPUK_RENGI} />Kopan hat</div>}
      {simAktif && <div><Cizgi renk={gunduz ? notr : PARLAK_RENGI} stil="dashed" hale={notr} />Trafiği taşıyan yedek hat</div>}
      {!ucB && <div><span className="rogar" />Rögar (kablo kavşağı; yoldan türetildi)</div>}
      {!ucB && <p>{KILIF_NOTU} Bina içi kablolar yalnız bina seçilince, şematik görünür.</p>}
    </div>
  )
}

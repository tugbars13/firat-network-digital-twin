// Henüz yapılmamış sekmenin yer tutucusu: hangi parçada geleceğini söyler (boş ekran yerine).
import s from './Yakinda.module.css'

export default function Yakinda({ sekme }) {
  return (
    <div className={s.kutu}>
      <h2>{sekme.ad}</h2>
      <p>Bu ekran {sekme.parca} parçasında gelecek (docs/arayuz_tasarimi.md bölüm 9).</p>
    </div>
  )
}

import { useApi } from '../api'
import { Icon, Link, Pic } from '../ui'

type Item = { id: string; name: string; img: string; label: string | null }
type Wall = { staff: Item[]; riders: Item[] }

function Tile({ p }: { p: Item }) {
  return (
    <Link className="ptile" to={`/v2/u/${p.id}`} label={`${p.name}'s profile`}>
      <Pic src={p.img} alt={`${p.name}'s plate`} ratio="1200/729" />
      <span className="pn"><span className="ell">{p.name}</span>{p.label && <i className={p.label === 'Impounded' ? 'imp' : ''}>{p.label}</i>}</span>
    </Link>
  )
}

export default function Plates() {
  const d = useApi<Wall>('plates', 300)
  const n = d ? d.staff.length + d.riders.length : 0
  return (
    <>
      <Link to="/v2/crew" className="backbar"><Icon name="back" />Crew</Link>
      <div className="phead rise">
        <h1>The plate <em>wall.</em></h1>
        <p>{d ? `${n} plates on the wall · tap one for the rider` : ' '}</p>
      </div>
      <main>
        {d && d.staff.length > 0 && (
          <section className="rise" style={{ '--n': 1 } as React.CSSProperties}><div className="sh"><h2>Staff</h2></div>
            <div className="pwall">{d.staff.map(p => <Tile key={p.id} p={p} />)}</div></section>
        )}
        {d && (
          <section className="rise" style={{ '--n': 2 } as React.CSSProperties}><div className="sh"><h2>Riders · newest first</h2></div>
            <div className="pwall">{d.riders.map(p => <Tile key={p.id} p={p} />)}</div></section>
        )}
        <div className="card slim"><Icon name="pen" size={18} /><span>Want yours on the wall?</span><Link to="/v2/plate" className="r">Plate maker<Icon name="chev" size={14} /></Link></div>
      </main>
    </>
  )
}

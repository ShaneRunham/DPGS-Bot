import { useMemo, useState } from 'react'
import { useApi } from '../api'
import { Icon, Link, type IconName } from '../ui'

type Row = { day: string; time: string; kind: string; icon: IconName; title: string; body: string; who: string | null }
const KINDS = [['', 'All'], ['staff', 'Staff'], ['del', 'Deleted'], ['edit', 'Edited'], ['join', 'Leaves'], ['nick', 'Names']] as const

export default function ModLog() {
  const d = useApi<{ rows: Row[] }>('modlog', 60)
  const [q, setQ] = useState(() => new URLSearchParams(location.search).get('q') ?? '')
  const [k, setK] = useState('')
  const [n, setN] = useState(40)
  const rows = useMemo(() => {
    const s = q.trim().toLowerCase()
    return (d?.rows ?? []).filter(r => (!k || r.kind === k) && (!s || `${r.title} ${r.body} ${r.who ?? ''}`.toLowerCase().includes(s)))
  }, [d, q, k])
  let day = ''
  return (
    <>
      <Link to="/v2/staff" className="backbar"><Icon name="back" />Staff</Link>
      <div className="phead rise"><h1>Mod <em>log.</em></h1><p>Staff actions, deleted and edited messages, joins and leaves · the last 200</p></div>
      <main>
        <label className="search sx"><Icon name="search" size={18} />
          <input type="search" placeholder="Search: a name, ban, crew rank…" value={q} onChange={e => { setQ(e.target.value); setN(40) }} autoComplete="off" enterKeyHint="search" aria-label="Search the mod log" /></label>
        <div className="fchips chips">{KINDS.map(([v, l]) => (
          <label key={v}><input type="radio" name="kind" checked={k === v} onChange={() => { setK(v); setN(40) }} /><span>{l}</span></label>))}</div>
        {d && (rows.length ? (
          <div className="card list ranklist modlog2">{rows.slice(0, n).map((r, i) => {
            const head = r.day !== day ? (day = r.day) : null
            return [head && <div key={`d${i}`} className="vch">{head}</div>,
              <div key={i} className="row crow" style={{ alignItems: 'flex-start' }}>
                <span className={`mli k-${r.kind}`}><Icon name={r.icon} size={15} /></span>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="row" style={{ gap: 8 }}><div className="nm" style={{ fontSize: 14, flex: 1, minWidth: 0 }}>{r.title}</div>
                    <div className="t3 sm" style={{ whiteSpace: 'nowrap' }}>{r.who ? `${r.who} · ` : ''}{r.time}</div></div>
                  {r.body && <div className="txt t2" style={{ marginTop: 2 }}>{r.body}</div>}
                </div></div>]
          })}</div>
        ) : <div className="card empty"><div className="iconbox"><Icon name="search" /></div><div><div className="nm">{q ? `Nothing matches “${q}”` : 'Nothing logged yet'}</div>
            <div className="t2 sm" style={{ marginTop: 2 }}>Only the last 200 entries are here. Older ones are in #staff-log › Mod log.</div></div></div>)}
        {rows.length > n && <button className="morebtn" style={{ marginTop: 0 }} onClick={() => setN(n + 40)}>Show more<Icon name="chev" size={16} /></button>}
      </main>
    </>
  )
}

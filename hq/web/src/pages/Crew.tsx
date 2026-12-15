import { useMemo, useState } from 'react'
import { useApi, type Person } from '../api'
import { Av, Icon, Link } from '../ui'

type Rider = Person & { rank: string | null; xp: number; username: string }
type CrewData = { people: Rider[]; ranks: { name: string; color: string }[]; plates?: number }

const STATUS = { online: 'Online', idle: 'Away', dnd: 'Do not disturb' }

const key = (s: string) => s.normalize('NFKD').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase()

function Face({ r, color }: { r: Rider; color?: string }) {
  return (
    <Link className="cface" to={`/v2/u/${r.id}`}>
      <span className="ring2" style={{ '--c': color ?? '#52525b' } as React.CSSProperties}><Av p={r} size={52} />{r.on && <i className={`ondot s-${r.on}`} aria-label={STATUS[r.on]} />}</span>
      <span className="n">{r.name}</span><span className="l mono">Lvl {r.level}</span>
    </Link>
  )
}

export default function Crew() {
  const [everyone, setEveryone] = useState(new URLSearchParams(location.search).get('all') === '1')
  const [q, setQ] = useState('')
  const d = useApi<CrewData>('crew', 120)
  const pick = (a: boolean) => { setEveryone(a); history.replaceState(null, '', a ? '/v2/crew?all=1' : '/v2/crew') }

  const { inCrew, shown, groups } = useMemo(() => {
    const people = d?.people ?? []
    const k = key(q)
    const hit = (r: Rider) => !k || key(r.name).includes(k) || key(r.username).includes(k)
    const inCrew = people.filter(r => r.rank)
    const shown = (everyone ? people : inCrew).filter(hit)
    const groups = (d?.ranks ?? []).map(rk => ({ ...rk, all: inCrew.filter(r => r.rank === rk.name).length,
      people: shown.filter(r => r.rank === rk.name).sort((a, b) => b.xp - a.xp) }))
    return { inCrew, shown, groups }
  }, [d, q, everyone])

  return (
    <>
      <div className="phead rise">
        <h1>The <em>crew.</em></h1>
        <p>{d ? `${inCrew.length} riders in the crew · ${d.people.filter(r => r.on).length} online now` :' '}</p>
      </div>
      <main>
        {d && (
          <div className="rankstrip rise" style={{ '--n': 1 } as React.CSSProperties}>
            {groups.map(g => (
              <a key={g.name} href={`#r-${g.name}`} className="rtile" style={{ '--c': g.color } as React.CSSProperties}
                onClick={e => { e.preventDefault(); if (everyone) pick(false); setTimeout(() => document.getElementById(`r-${g.name}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }), 30) }}>
                <b>{g.all}</b><span className="mono">{g.name}</span><i style={{ width: `${inCrew.length ? 100 * g.all / inCrew.length : 0}%` }} />
              </a>))}
          </div>
        )}
        {d && !!d.plates && (
          <Link to="/v2/plates" className="card empty rise"><div className="iconbox"><Icon name="pen" /></div>
            <div style={{ flex: 1 }}><div className="nm">The plate wall</div><div className="t2 sm">Everyone's plate · {d.plates} so far</div></div>
            <Icon name="chev" size={18} /></Link>
        )}
        <div className="crewtools rise" style={{ '--n': 2 } as React.CSSProperties}>
        <label className="search sx" style={{ '--n': 2 } as React.CSSProperties}><Icon name="search" size={18} />
          <input type="search" placeholder="Search the crew" value={q} onChange={e => setQ(e.target.value)} autoComplete="off" enterKeyHint="search" aria-label="Search the crew" /></label>
        <div className="seg2">
          <span className="knob" style={{ transform: `translateX(${everyone ? 100 : 0}%)` }} />
          <button className={everyone ? '' : 'on'} onClick={() => pick(false)}>Crew</button>
          <button className={everyone ? 'on' : ''} onClick={() => pick(true)}>Everyone</button>
        </div>
        </div>
        {d && !shown.length && (
          <div className="card empty"><div className="iconbox"><Icon name="search" /></div><div><div className="nm">Nobody called “{q}”</div>
            <div className="t2 sm" style={{ marginTop: 2 }}>{everyone ? 'Check the spelling, or they might have left.' : 'Try Everyone, they might not be in the crew yet.'}</div></div></div>
        )}
        {d && !everyone && groups.filter(g => g.people.length || !q).map((g, i) => (
          <section key={g.name} id={`r-${g.name}`} className="rise" style={{ '--n': 3 + i, scrollMarginTop: 16 } as React.CSSProperties}>
            <div className="sh"><h2 style={{ '--dot': g.color } as React.CSSProperties} className="rk">{g.name} riders · {g.people.length}</h2></div>
            <div className="card cgrid">{g.people.length ? g.people.map(r => <Face key={r.id} r={r} color={g.color} />)
              : <div className="t3" style={{ gridColumn: '1 / -1', padding: '4px 4px' }}>Nobody yet</div>}</div>
          </section>
        ))}
        {d && everyone && shown.length > 0 && (
          <div className="card cgrid rise" style={{ '--n': 3 } as React.CSSProperties}>
            {[...shown].sort((a, b) => key(a.name).localeCompare(key(b.name))).map(r => <Face key={r.id} r={r} color={d.ranks.find(k => k.name === r.rank)?.color} />)}
          </div>
        )}
      </main>
    </>
  )
}

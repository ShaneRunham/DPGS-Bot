import { useMemo, useState } from 'react'
import { useApi, type Person } from '../api'
import { Av, Chip, Icon, Link } from '../ui'

type Rider = Person & { rank: string | null; xp: number; tenure: string | null; username: string; plate: string | null }
type CrewData = { people: Rider[]; ranks: { name: string; color: string }[] }

const key = (s: string) => s.normalize('NFKD').replace(/[^\p{L}\p{N}]/gu, '').toLowerCase()

function Row({ r, chip }: { r: Rider; chip?: boolean }) {
  return (
    <Link className="row crow" to={`/v2/u/${r.id}`}><Av p={r} size={38} />
      <div style={{ flex: 1, minWidth: 0 }}><div className="nm ell">{r.name}</div>
        <div className="meta">{chip && <Chip p={r} />}<span className="ell">Level {r.level}{!chip && r.tenure ? ` · ${r.tenure}` : ''}</span></div></div>
      {r.plate ? <img className="plate" src={r.plate} alt="" loading="lazy" /> : <span className="noplate mono">No plate</span>}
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
        <span className="pillx mono"><span className="dot" /><b>{d ? inCrew.length : '–'}</b>riders in the crew</span>
        <h1>The <em>crew.</em></h1>
        <p>{d ? `${d.people.length} in the server. Pass a tryout to get your rank.` : ' '}</p>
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
        <label className="search sx rise" style={{ '--n': 2 } as React.CSSProperties}><Icon name="search" size={18} />
          <input type="search" placeholder="Search the crew" value={q} onChange={e => setQ(e.target.value)} autoComplete="off" enterKeyHint="search" aria-label="Search the crew" /></label>
        <div className="seg2 rise" style={{ '--n': 2 } as React.CSSProperties}>
          <span className="knob" style={{ transform: `translateX(${everyone ? 100 : 0}%)` }} />
          <button className={everyone ? '' : 'on'} onClick={() => pick(false)}>Crew</button>
          <button className={everyone ? 'on' : ''} onClick={() => pick(true)}>Everyone</button>
        </div>
        {d && !shown.length && (
          <div className="card empty"><div className="iconbox"><Icon name="search" /></div><div><div className="nm">Nobody called “{q}”</div>
            <div className="t2 sm" style={{ marginTop: 2 }}>{everyone ? 'Check the spelling, or they might have left.' : 'Try Everyone, they might not be in the crew yet.'}</div></div></div>
        )}
        {d && !everyone && groups.filter(g => g.people.length || !q).map((g, i) => (
          <section key={g.name} id={`r-${g.name}`} className="rise" style={{ '--n': 3 + i, scrollMarginTop: 16 } as React.CSSProperties}>
            <div className="sh"><h3 style={{ '--dot': g.color } as React.CSSProperties} className="rk">{g.name} riders · {g.people.length}</h3></div>
            <div className="card list ranklist">{g.people.length ? g.people.map(r => <Row key={r.id} r={r} />)
              : <div className="row t3" style={{ padding: '14px 16px' }}>Nobody yet</div>}</div>
          </section>
        ))}
        {d && everyone && shown.length > 0 && (
          <div className="card list ranklist rise" style={{ '--n': 3 } as React.CSSProperties}>
            {[...shown].sort((a, b) => key(a.name).localeCompare(key(b.name))).map(r => <Row key={r.id} r={r} chip />)}
          </div>
        )}
      </main>
    </>
  )
}

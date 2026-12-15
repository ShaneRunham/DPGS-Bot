import { useEffect, useState } from 'react'
import { useApi, type Person } from '../api'
import { Av, Icon, Link, Podium } from '../ui'

type Row = Person & { xp: number; badge: string | null }
type RanksData = { all: boolean; rows: Row[]; total: number; you: (Row & { pos: number }) | null; resetAt: number | null }

function useNow(ms = 30000) {
  const [now, setNow] = useState(Date.now())
  useEffect(() => { const t = setInterval(() => setNow(Date.now()), ms); return () => clearInterval(t) }, [ms])
  return now
}

function left(at: number, now: number) {
  const s = Math.max(0, at - now / 1000), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60)
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`
}

function RankRow({ r, n, mine, lead }: { r: Row; n: number; mine: boolean; lead?: number }) {
  return (
    <Link className={`row rrow${mine ? ' you' : ''}`} to={`/v2/u/${r.id}`}>
      <span className="rpos mono">{n}</span><Av p={r} size={36} />
      <div style={{ flex: 1, minWidth: 0 }}><div className="nm ell">{r.name}{mine && <span className="youtag mono">You</span>}</div>
        <div className="meta ell">Level {r.level} · {r.badge ?? 'No badge yet'}</div></div>
      <div className="r xp">{r.xp.toLocaleString('en-GB')}<span>XP</span></div>
      {lead && r.xp / lead >= 0.04 ? <span className="gap" style={{ '--k': Math.min(1, r.xp / lead) } as React.CSSProperties} /> : null}
    </Link>
  )
}

export default function Ranks() {
  const [more, setMore] = useState(false)
  const [all, setAll] = useState(new URLSearchParams(location.search).get('all') === '1')
  const d = useApi<RanksData>(all ? 'ranks?all=1' : 'ranks', 60)
  const now = useNow()
  const pick = (a: boolean) => { setAll(a); history.replaceState(null, '', a ? '/v2/ranks?all=1' : '/v2/ranks') }
  const showing = d && d.all === all ? d : null
  const inList = showing?.you && showing.you.pos <= (more ? showing.rows.length : Math.min(10, showing.rows.length))

  return (
    <>
      <div className="phead rise">
        <span className="pillx mono"><span className="dot" />
          {showing?.resetAt ? <><b>{left(showing.resetAt, now)}</b>until reset</> : <><b>{showing?.total ?? '–'}</b>riders ranked</>}</span>
        <h1>Top <em>riders.</em></h1>
        <p>Chat, voice and clips in #media all earn XP.{!all && ' Resets Sundays at 7pm.'}</p>
      </div>
      <main>
        <div className="seg2 rise" style={{ '--n': 1 } as React.CSSProperties}>
          <span className="knob" style={{ transform: `translateX(${all ? 100 : 0}%)` }} />
          <button className={all ? '' : 'on'} onClick={() => pick(false)}>This week</button>
          <button className={all ? 'on' : ''} onClick={() => pick(true)}>All time</button>
        </div>
        {showing && (showing.rows.length ? <>
          <div className="rise" style={{ '--n': 2 } as React.CSSProperties} key={`p${all}`}><Podium top={showing.rows.slice(0, 3)} me={showing.you?.id} /></div>
          {showing.rows.length > 3 && (
            <div className="card list ranklist rise" style={{ '--n': 3 } as React.CSSProperties} key={`l${all}`}>
              {showing.rows.slice(3, more ? undefined : 10).map((r, i) => <RankRow key={r.id} r={r} n={i + 4} mine={r.id === showing.you?.id} lead={showing.rows[3].xp} />)}
            </div>)}
          {!more && showing.rows.length > 10 && (
            <button className="morebtn" onClick={() => setMore(true)}>Show all {showing.rows.length}<Icon name="chev" size={16} /></button>)}
        </> : <div className="card pad t2">No XP yet{all ? '' : ' this week'}. Say something in chat to get on the board.</div>)}
        {showing && !inList && (
          <div className="mebar">{showing.you
            ? <RankRow r={showing.you} n={showing.you.pos} mine />
            : <div className="row t2" style={{ padding: '12px 16px' }}>Earn some XP to get on the board</div>}</div>
        )}
      </main>
    </>
  )
}

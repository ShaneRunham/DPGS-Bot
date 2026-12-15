import { useState } from 'react'
import { act, useApi, useCountUp, type Person } from '../api'
import { FeedRow, type Feed } from '../feed'
import { Notifications } from '../push'
import { Chip, Icon, Link, Pic } from '../ui'

type RiderData = Person & {
  isMe: boolean; viewerStaff: boolean; badge: string | null; into: number; need: number
  next: { level: number; badge: string; emoji: string } | null
  week: number; weekPos: number | null; all: number; allPos: number | null; tenure: string | null; anniv: string | null; inCrew: boolean
  card: string; plate: string | null; hasPlate: boolean; discord: string; feed: Feed[]
  push: { key: string; topics: { id: string; label: string }[] } | null
  staff: { rank: string; since: string; sinceSet: boolean; today: string; temp: string | null } | null
}

const n = (x: number) => x.toLocaleString('en-GB')

async function shareCard(url: string, name: string) {
  try {
    const blob = await (await fetch(url)).blob()
    const file = new File([blob], `${name}-dpgs-card.png`, { type: 'image/png' })
    if (navigator.canShare?.({ files: [file] })) { await navigator.share({ files: [file], title: 'My DPGS rider card' }); return }
  } catch { /* cancelled or not supported: fall through */ }
  open(url, '_blank')
}

const RANKS = [['none', 'Not in crew', '#a1a1aa'], ['prospect', 'Prospect', '#beff0c'], ['certi', 'Certi', '#3da9ff'], ['elite', 'Elite', '#ff999e']] as const

function StaffBox({ d, s }: { d: RiderData; s: NonNullable<RiderData['staff']> }) {
  const [day, setDay] = useState(s.since)
  const [days, setDays] = useState(3)
  return (
    <section><div className="sh"><h2>Staff controls</h2><span className="t3 sm">Only staff see this</span></div>
      <div className="card pad staffbox">
        <div><div className="mono lblm">Crew rank</div>
          <div className="opt">{RANKS.map(([v, l, c]) => (
            <button key={v} className={s.rank === v ? 'on' : ''} style={{ '--c': c } as React.CSSProperties}
              onClick={() => s.rank !== v && act('rank', { uid: d.id, rank: v }, `Make ${d.name} ${l}?`)}>{l}</button>))}</div></div>
        <div className="row ctl"><div style={{ flex: 1 }}><div className="mono lblm">Time in the crew</div>
          <div className="nm">{d.tenure ?? (d.inCrew ? 'Under a month' : 'Not in the crew')}</div>
          <div className="t3 sm">{s.sinceSet ? `Since ${s.since}` : 'From their Discord join date'}</div></div>
          <div className="r row" style={{ gap: 6 }}><input type="date" value={day} max={s.today} onChange={e => setDay(e.target.value)} aria-label="Joined the crew on" />
            <button className="ibtn" onClick={() => act('since', { uid: d.id, date: day })}>Set</button></div></div>
        <div className="row ctl"><div style={{ flex: 1 }}><div className="mono lblm">Temp Staff</div><div className="nm">{s.temp ? `Until ${s.temp}` : 'Not temp staff'}</div></div>
          <div className="r row" style={{ gap: 6 }}><input type="number" min={1} max={30} value={days} onChange={e => setDays(+e.target.value)} aria-label="Days" /><span className="t3 sm">days</span>
            <button className="ibtn" onClick={() => act('temp', { uid: d.id, days }, `Make ${d.name} Temp Staff for ${days} day(s)?`)}><Icon name="key" size={14} />Give</button></div></div>
        <div className="t3 sm">Every change is logged in #staff-log with your name.</div>
      </div>
    </section>
  )
}

export default function Rider({ id }: { id: string }) {
  const d = useApi<RiderData>(`rider?id=${id}`, 60)
  const [zoom, setZoom] = useState<string | null>(null)
  const level = useCountUp(d?.level ?? 0, 700)
  if (!d) return <div className="phead"><h1>&nbsp;</h1></div>
  const pct = d.need ? Math.round(100 * d.into / d.need) : 100

  return (
    <>
      {!d.isMe && <Link to="/v2/crew" className="backbar"><Icon name="back" />Crew</Link>}
      <div className="phead rise">
        <h1 className={d.name.length > 12 ? 'long' : ''}>{d.isMe ? <>Your <em>card.</em></> : <><em>{d.name}.</em></>}</h1>
        <div className="meta" style={{ marginTop: 10 }}><Chip p={d} /><span>Level {d.level} · {d.badge ?? 'No badge yet'}</span></div>
      </div>
      <main>
        {d.anniv && <div className="anniv rise"><span className="conf" aria-hidden="true">🎉</span>
          <div><div className="nm">{d.anniv.toLowerCase()} in the crew</div><div className="t2 sm">{d.isMe ? 'Happy crew anniversary! Thanks for riding with DPGS.' : `It's ${d.name}'s crew anniversary.`}</div></div></div>}
        <button className="ridercard rise" style={{ '--n': 1 } as React.CSSProperties} onClick={() => setZoom(`${d.card}&w=1400`)} aria-label="Open rider card">
          <Pic src={d.card} alt="Rider card" ratio="1400/860" />
        </button>
        <div className="acts2 rise" style={{ '--n': 2 } as React.CSSProperties}>
          {d.isMe ? <>
            <button className="gbtn" onClick={() => shareCard(`${d.card}&w=1400&fmt=png`, d.name)}><Icon name="share" size={18} />Share card</button>
            <Link className="obtn" to="/v2/plate"><Icon name="pen" size={18} />{d.hasPlate ? "Edit plate" : "Make plate"}</Link>
          </> : <a className="obtn" href={d.discord}><Icon name="send" size={18} />Open in Discord</a>}
        </div>

        <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h2>Progress</h2></div>
          <div className="card pad prog">
            <div className="row"><div className="lvl"><small className="mono">Lvl</small>{level}</div>
              <div className="r t2 sm">{n(d.need - d.into)} XP to level {d.level + 1}</div></div>
            <div className="bar grow"><i style={{ width: `${pct}%` }} /></div>
            <div className="row nextb"><div className="iconbox">{d.next ? d.next.emoji : '🐐'}</div>
              <div><div className="nm">{d.next ? d.next.badge : 'Every badge earned'}</div>
                <div className="t2 sm">{d.next ? `Next badge at level ${d.next.level}` : 'Top of the ladder'}</div></div></div>
          </div></section>

        <div className="tiles3 rise" style={{ '--n': 4 } as React.CSSProperties}>
          <div className="tile3"><span className="mono">This week</span><b>{n(d.week)}</b><small>{d.weekPos ? `#${d.weekPos} in DPGS` : 'XP'}</small></div>
          <div className="tile3"><span className="mono">All time</span><b>{n(d.all)}</b><small>{d.allPos ? `#${d.allPos} in DPGS` : 'XP'}</small></div>
          <div className="tile3"><span className="mono">In the crew</span><b className="tx">{d.tenure ?? (d.inCrew ? '< 1 Month' : '–')}</b><small>{d.inCrew ? 'Crew rider' : 'Not in the crew'}</small></div>
        </div>

        {d.plate && (
          <section className="rise" style={{ '--n': 5 } as React.CSSProperties}><div className="sh"><h2>Plate</h2></div>
            <button className="card pad platebox" onClick={() => setZoom(`${d.plate}&w=1400`)} aria-label="Open plate"><Pic src={d.plate} alt="Plate" ratio="1200/729" className="platepic" /></button>
          </section>
        )}

        {d.feed.length > 0 && (
          <section className="rise" style={{ '--n': 6 } as React.CSSProperties}><div className="sh"><h2>Recent</h2></div>
            <div className="card list feed">{d.feed.map((e, i) => <FeedRow key={i} e={e} own />)}</div></section>
        )}

        {d.staff && <StaffBox d={d} s={d.staff} />}
        {d.isMe && <>
          {d.push && <Notifications pushKey={d.push.key} topics={d.push.topics} />}
          <Link to="/v2/rules" className="card empty rules-link"><div className="iconbox"><Icon name="shield" /></div>
          <div style={{ flex: 1, minWidth: 0 }}><div className="nm">Rules & who to ask</div><div className="t2 sm" style={{ marginTop: 2 }}>The server and rideout rules, and the staff to talk to</div></div><Icon name="chev" /></Link>
          <a href="/logout" className="logout mono">Log out</a>
        </>}
      </main>
      {zoom && <div className="lightbox" onClick={() => setZoom(null)}><img src={zoom} alt="" /><span>Tap to close</span></div>}
    </>
  )
}

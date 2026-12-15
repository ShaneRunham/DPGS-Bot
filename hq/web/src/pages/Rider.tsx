import { useState } from 'react'
import { useApi, useCountUp, type Person } from '../api'
import { FeedRow, type Feed } from '../feed'
import { Chip, Icon, Link, Pic } from '../ui'

type RiderData = Person & {
  isMe: boolean; viewerStaff: boolean; badge: string | null; into: number; need: number
  next: { level: number; badge: string; emoji: string } | null
  week: number; weekPos: number | null; all: number; allPos: number | null; tenure: string | null; inCrew: boolean
  card: string; plate: string | null; hasPlate: boolean; discord: string; feed: Feed[]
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
        <button className="ridercard rise" style={{ '--n': 1 } as React.CSSProperties} onClick={() => setZoom(`${d.card}?w=1400`)} aria-label="Open rider card">
          <Pic src={d.card} alt="Rider card" ratio="1400/860" />
        </button>
        <div className="acts2 rise" style={{ '--n': 2 } as React.CSSProperties}>
          {d.isMe ? <>
            <button className="gbtn" onClick={() => shareCard(`${d.card}?w=1400&fmt=png`, d.name)}><Icon name="share" size={18} />Share card</button>
            <a className="obtn" href="/plate"><Icon name="pen" size={18} />{d.hasPlate ? 'Edit plate' : 'Make plate'}</a>
          </> : <a className="obtn" href={d.discord}><Icon name="send" size={18} />Open in Discord</a>}
        </div>

        <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h3>Progress</h3></div>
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
          <section className="rise" style={{ '--n': 5 } as React.CSSProperties}><div className="sh"><h3>Plate</h3></div>
            <button className="card pad platebox" onClick={() => setZoom(`${d.plate}?w=1400`)} aria-label="Open plate"><Pic src={d.plate} alt="Plate" ratio="1200/729" className="platepic" /></button>
          </section>
        )}

        {d.feed.length > 0 && (
          <section className="rise" style={{ '--n': 6 } as React.CSSProperties}><div className="sh"><h3>Recent</h3></div>
            <div className="card list feed">{d.feed.map((e, i) => <FeedRow key={i} e={e} own />)}</div></section>
        )}

        {!d.isMe && d.viewerStaff && (
          <a className="card slim" href={`/u/${d.id}`}><Icon name="shield" size={18} /><span>Staff controls</span><span className="r t3 sm">Open in today's app</span></a>
        )}
        {d.isMe && <>
          <a className="card slim" href="/me"><Icon name="bell" size={18} /><span>Notifications</span><span className="r t3 sm">Set up in today's app</span></a>
          <a href="/logout" className="logout mono">Log out</a>
        </>}
      </main>
      {zoom && <div className="lightbox" onClick={() => setZoom(null)}><img src={zoom} alt="" /><span>Tap to close</span></div>}
    </>
  )
}

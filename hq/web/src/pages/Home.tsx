import { useApi, useCountUp, type Person } from '../api'
import { Av, Chip, Icon, Link } from '../ui'

type Clip = { kind: 'video' | 'image' | 'link'; src: string; thumb: string | null; site: string | null; jump: string
  cap: string; fires: number; ago: string; by: Person }
type Voicer = Person & { muted: boolean; deaf: boolean; live: boolean }
type You = Person & { into: number; need: number; week: number; weekPos: number | null; allPos: number | null
  next: { level: number; badge: string } | null }
type Feed = { kind: 'level' | 'rank' | 'plate'; who: Person; ago: string; level?: number; badge?: string | null
  joined?: boolean; rank?: string | null; plate?: string; text?: string | null }
type HomeData = {
  greet: string; name: string; bls: number | null
  voice: { name: string; people: Voicer[] }[]; quiet: string[]; joinMain: string | null
  ride: { name: string; url: string; when: string; interested: number } | null
  clips: Clip[]; top: (Person & { xp: number })[]; you: You; feed: Feed[]
}

/** From this many people in one voice chat, show faces in a grid instead of a list. */
const COMPACT = 5
const BLS = 'https://www.roblox.com/games/114502773150473'

function and(list: string[]) {
  return list.length === 1 ? list[0] : list.slice(0, -1).join(', ') + ' and ' + list[list.length - 1]
}

function Voice({ d }: { d: HomeData }) {
  if (!d.voice.length) return (
    <div className="card empty vcempty" style={{ alignItems: 'center' }}>
      <div className="iconbox"><Icon name="mic" /></div>
      <div style={{ flex: 1, minWidth: 0 }}><div className="nm">Nobody's in voice</div>
        <div className="t2 sm">Be the first in, the crew will follow</div></div>
      {d.joinMain && <a className="btn sm sec r" href={d.joinMain}><Icon name="mic" size={16} />Join Main VC</a>}
    </div>
  )
  return (
    <div className="card list">
      {d.voice.map(v => [
        <div key={v.name} className="vch"><Icon name="mic" size={16} />{v.name}<span className="r">{v.people.length} in</span></div>,
        ...(v.people.length >= COMPACT ? [
          <div key={v.name + '-grid'} className="vgrid">{v.people.map(p => (
            <Link key={p.id} to={`/v2/u/${p.id}`} className="vface enter">
              <span className="ava"><Av p={p} size={48} />
                {(p.muted || p.deaf || p.live) && <span className={`st${p.live ? ' lv' : ''}`}><Icon name={p.live ? 'cast' : p.deaf ? 'deaf' : 'micoff'} size={11} /></span>}</span>
              <span className="n">{p.name}</span><span className="l mono">Lvl {p.level}</span>
            </Link>))}</div>,
        ] : v.people.map(p => (
          <Link key={p.id} className="row enter" to={`/v2/u/${p.id}`}><Av p={p} size={36} />
            <div><div className="nm">{p.name}</div><div className="meta"><Chip p={p} /><span>Level {p.level}</span></div></div>
            <span className="vs">{p.live && <span className="lv" title="Live"><Icon name="cast" size={16} /></span>}
              {p.muted && <span className="on" title="Muted"><Icon name="micoff" size={16} /></span>}
              {p.deaf && <span className="on" title="Deafened"><Icon name="deaf" size={16} /></span>}</span></Link>
        ))),
      ])}
      {d.quiet.length > 0 && (
        <div className="vch" style={{ paddingBottom: 14 }}><Icon name="mic" size={16} />
          <span className="t3">{and(d.quiet)} {d.quiet.length === 1 ? 'is' : 'are'} empty</span></div>
      )}
    </div>
  )
}

function ClipTile({ c }: { c: Clip }) {
  const badge = (label: string) => <span className="badge"><Icon name="play" size={12} />{label}</span>
  const media = c.kind === 'link' ? (
    <a className="media" href={c.src} target="_blank" rel="noopener">
      {c.thumb ? <><img src={c.thumb} alt="" loading="lazy" />{badge(c.site ?? 'Clip')}</> : <>
        <img className="sitebg" src={c.by.av} alt="" loading="lazy" />
        <span className="site"><span className="playc"><Icon name="play" size={22} /></span><b>{c.site}</b><span className="t3 sm">Tap to watch</span></span>
      </>}
    </a>
  ) : c.kind === 'video' ? (
    <a className="media" href={c.jump}><img src={c.thumb ?? ''} alt="" loading="lazy" />{badge('Video')}</a>
  ) : (
    <a className="media" href={c.src}><img src={c.thumb ?? ''} alt={c.cap} loading="lazy" /></a>
  )
  return (
    <div className="tile">{media}
      <div className="by"><Av p={c.by} size={20} /><span className="nm">{c.by.name}</span>
        <span className="r t3" style={{ whiteSpace: 'nowrap' }}>{c.fires ? `🔥 ${c.fires} · ` : ''}{c.ago}</span></div>
      <div className="cap">{c.cap || ' '}</div>
    </div>
  )
}

function FeedRow({ e }: { e: Feed }) {
  const what = e.kind === 'level' ? 'levelled up' : e.kind === 'rank' ? (e.joined ? 'joined the crew' : `made ${e.rank}`)
    : e.text ? 'made a new plate' : 'updated their plate'
  return (
    <Link className="row frow" to={`/v2/u/${e.who.id}`}>
      <span className="fav"><Av p={e.who} size={36} /><span className={`fk k-${e.kind}`}>
        <Icon name={e.kind === 'level' ? 'trophy' : e.kind === 'rank' ? 'shield' : 'pen'} size={11} /></span></span>
      <div className="ftxt"><div className="fl1"><b>{e.who.name}</b> {what}</div>
        <div className="t3 mono">{e.ago} ago{e.badge && <> · <span className="acc">{e.badge}</span></>}</div></div>
      {e.kind === 'level' && <span className="flv"><small className="mono">Lvl</small>{e.level}</span>}
      {e.kind === 'rank' && e.who.chip[1] && <Chip p={e.who} />}
      {e.kind === 'plate' && e.plate && <img className="plate" src={e.plate} alt="" loading="lazy" />}
    </Link>
  )
}

function YouCard({ y }: { y: You }) {
  const level = useCountUp(y.level, 700)
  const pct = y.need ? Math.round(100 * y.into / y.need) : 100
  return (
    <Link to="/v2/me" className="card youcard rise">
      <div className="row" style={{ position: 'relative' }}>
        <div className="ring" style={{ '--p': `${pct}%` } as React.CSSProperties}><img src={y.av} alt="" /></div>
        <div style={{ flex: 1, minWidth: 0 }}>
          <div className="lvl"><small className="mono">Lvl</small>{level}</div>
          <div className="meta" style={{ marginTop: 6 }}><Chip p={y} />{y.next && <span>Next badge at {y.next.level}</span>}</div>
        </div>
        <Icon name="chev" size={18} />
      </div>
      <div className="bar grow"><i style={{ width: `${pct}%` }} /></div>
      <div className="facts">
        <span><b>{(y.need - y.into).toLocaleString('en-GB')}</b> XP to {y.level + 1}</span>
        {y.weekPos && <span><b>#{y.weekPos}</b> this week</span>}
        {y.allPos && <span><b>#{y.allPos}</b> all time</span>}
      </div>
    </Link>
  )
}

function Hero({ d, bls }: { d: HomeData; bls: number }) {
  const people = d.voice.flatMap(v => v.people)
  const main = d.voice.find(v => v.name === 'Main VC')
  const line = !people.length ? "Nobody's in voice yet. Be the first in."
    : main && main.people.length === people.length ? `${people.length} in Main VC right now`
    : `${people.length} in voice right now`
  return (
    <div className="hero rise">
      <img className="mark" src="/static/icon.png" alt="" />
      <span className="pillx mono"><span className="dot" /><b>{d.bls != null ? bls.toLocaleString('en-GB') : '–'}</b>riding BLS now</span>
      <h1 className={d.name.length > 11 ? 'long' : ''}>{d.greet},<br /><em>{d.name}.</em></h1>
      <div className="who">
        {people.length > 0 && <span className="faces">{people.slice(0, 5).map(p => <img key={p.id} src={p.av} alt="" />)}</span>}
        <span>{line}</span>
      </div>
      <div className="acts">
        <a className="gbtn" href={BLS}><Icon name="play" size={18} />Play BLS</a>
        {d.joinMain && <a className="obtn" href={d.joinMain}><Icon name="mic" size={18} />Join VC</a>}
      </div>
    </div>
  )
}

export default function Home() {
  const d = useApi<HomeData>('home', 20)
  const bls = useCountUp(d?.bls ?? 0)
  return (
    <>
      {d && <Hero d={d} bls={bls} />}
      {d && (
        <main style={{ marginTop: 14 }}>
          {d.you && <YouCard y={d.you} />}
          <section className="rise" style={{ '--n': 2 } as React.CSSProperties}><div className="sh"><h3>In voice</h3><span className="live"><i />Live</span></div><Voice d={d} /></section>
          {d.feed?.length > 0 && (
            <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h3>Crew activity</h3></div>
              <div className="card list feed">{d.feed.map((e, i) => <FeedRow key={`${e.kind}${e.who.id}${e.ago}${i}`} e={e} />)}</div></section>
          )}
          <section className="rise" style={{ '--n': 3 } as React.CSSProperties}><div className="sh"><h3>Next rideout</h3></div>
            {d.ride ? (
              <a className="card empty" href={d.ride.url}><div className="iconbox"><Icon name="cal" /></div>
                <div style={{ flex: 1 }}><div className="nm">{d.ride.name}</div><div className="t2 sm">{d.ride.when} · {d.ride.interested} interested</div></div>
                <span className="ibtn">Interested</span></a>
            ) : (
              <div className="card slim"><Icon name="cal" size={18} /><span>No rides planned yet</span><a href="/me" className="r">Get pinged<Icon name="chev" size={14} /></a></div>
            )}
          </section>
          {d.clips.length > 0 && (
            <section className="rise" style={{ '--n': 4 } as React.CSSProperties}><div className="sh"><h3>Latest clips</h3><Link to="/v2/clips">All clips<Icon name="chev" size={16} /></Link></div>
              <div className="clips swipe">{d.clips.map(c => <ClipTile key={c.jump} c={c} />)}</div></section>
          )}
          <section className="rise" style={{ '--n': 5 } as React.CSSProperties}><div className="sh"><h3>Top this week</h3><Link to="/v2/ranks">Leaderboard<Icon name="chev" size={16} /></Link></div>
            {d.top.length ? (
              <div className="podium">{[1, 0, 2].filter(i => d.top[i]).map(i => {
                const p = d.top[i]
                return (
                  <Link key={p.id} to={`/v2/u/${p.id}`} className={`step s${i + 1}`}>
                    <span className="pa"><Av p={p} size={i ? 48 : 64} /><span className="pn mono">{i + 1}</span></span>
                    <span className="pname">{p.name}</span>
                    <span className="pxp mono">{p.xp.toLocaleString('en-GB')} XP</span>
                    <span className="block" />
                  </Link>)
              })}</div>
            ) : <div className="card pad t2">No XP yet this week</div>}
          </section>
        </main>
      )}
    </>
  )
}

import { useApi, type Person } from '../api'
import { Av, Chip, Icon, Link } from '../ui'

type Clip = { kind: 'video' | 'image' | 'link'; src: string; thumb: string | null; site: string | null; jump: string
  cap: string; fires: number; ago: string; by: Person }
type HomeData = {
  greet: string; name: string; bls: number | null
  voice: { name: string; people: Person[] }[]; quiet: string[]; joinMain: string | null
  ride: { name: string; url: string; when: string; interested: number } | null
  clips: Clip[]; top: (Person & { xp: number })[]
}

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
        ...v.people.map(p => (
          <Link key={p.id} className="row" to={`/v2/u/${p.id}`}><Av p={p} size={36} />
            <div><div className="nm">{p.name}</div><div className="meta"><Chip p={p} /><span>Level {p.level}</span></div></div></Link>
        )),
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

export default function Home() {
  const d = useApi<HomeData>('home', 30)
  return (
    <>
      <div className="title">Home</div>
      <div className="subtitle">{d ? `${d.greet}, ${d.name}` : ' '}</div>
      <div className="upd"><Icon name="clock" size={13} /><span>{d ? 'Updated just now' : 'Loading…'}</span></div>
      {d && (
        <main>
          <div className="card pad row">
            <div><div className="lbl">Playing BLS right now</div><div className="stat">{d.bls != null ? d.bls.toLocaleString('en-GB') : '–'}</div></div>
            <a className="btn sm sec r" href={BLS}><Icon name="play" size={16} />Play BLS</a>
          </div>
          <section><div className="sh"><h3>In voice</h3><span className="live"><i />Live</span></div><Voice d={d} /></section>
          <section><div className="sh"><h3>Next rideout</h3></div>
            {d.ride ? (
              <a className="card empty" href={d.ride.url}><div className="iconbox"><Icon name="cal" /></div>
                <div style={{ flex: 1 }}><div className="nm">{d.ride.name}</div><div className="t2 sm">{d.ride.when} · {d.ride.interested} interested</div></div>
                <span className="ibtn">Interested</span></a>
            ) : (
              <div className="card empty"><div className="iconbox"><Icon name="cal" /></div><div><div className="nm">No rides planned yet</div>
                <div className="t2 sm" style={{ marginTop: 2 }}>Planned rides appear here with a reminder. Turn on Rideouts pings so you never miss one.</div></div></div>
            )}
          </section>
          {d.clips.length > 0 && (
            <section><div className="sh"><h3>Latest clips</h3><Link to="/v2/clips">All clips<Icon name="chev" size={16} /></Link></div>
              <div className="clips swipe">{d.clips.map(c => <ClipTile key={c.jump} c={c} />)}</div></section>
          )}
          <section><div className="sh"><h3>Top this week</h3><Link to="/v2/ranks">Leaderboard<Icon name="chev" size={16} /></Link></div>
            <div className="card list">
              {d.top.length ? d.top.map((p, n) => (
                <Link key={p.id} className="row" to={`/v2/u/${p.id}`}><span className={`pos p${n + 1}`}>{n + 1}</span><Av p={p} size={32} />
                  <div className="nm">{p.name}</div><div className="r xp">{p.xp.toLocaleString('en-GB')}<span>XP</span></div></Link>
              )) : <div className="row t2">No XP yet this week</div>}
            </div></section>
        </main>
      )}
    </>
  )
}
